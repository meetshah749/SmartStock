"""One personal upstream feed, reference-counted subscriptions, bounded fan-out."""

import asyncio
import json
import random
import time
from collections import Counter
from datetime import datetime, timezone
from urllib.parse import urlparse
from uuid import uuid4

import websockets

from app.integrations.market_data.errors import ProviderUnavailable
from app.integrations.market_data.upstox_proto import MarketDataFeedV3_pb2 as wire
from app.integrations.market_data.validation import number, timestamp


def decode_ticks(raw: bytes) -> list[dict]:
    message = wire.FeedResponse()
    message.ParseFromString(raw)
    result = []
    for key, feed in message.feeds.items():
        # Only LTPC mode is subscribed. Do not interpret unset protobuf fields as prices.
        if not feed.HasField("ltpc"):
            continue
        price = number(feed.ltpc.ltp, positive=True)
        stamp = timestamp(feed.ltpc.ltt)
        if price is None or stamp is None:
            continue
        previous = number(feed.ltpc.cp, positive=True)
        age = (datetime.now(timezone.utc) - datetime.fromisoformat(stamp)).total_seconds()
        result.append(
            {
                "instrument_id": key,
                "provider_instrument_key": key,
                "price": price,
                "prev_close": previous,
                "timestamp": stamp,
                "source": "Upstox Market Data Feed V3",
                "currency": "INR",
                "timezone": "Asia/Kolkata",
                "data_status": "LIVE" if -5 <= age <= 60 else "STALE",
                "received_at": datetime.now(timezone.utc).isoformat(),
                "fields": "LTPC",
            }
        )
    return result


class UpstoxStream:
    def __init__(self, provider, connector=websockets.connect):
        self.provider = provider
        self.connector = connector
        self.references: Counter[str] = Counter()
        self.symbol_keys: dict[str, str] = {}
        self.listeners: set[asyncio.Queue] = set()
        self.observers: set = set()
        self.changed = asyncio.Event()
        self.task: asyncio.Task | None = None
        self.connected = False
        self.last_tick = 0.0

    def is_fresh(self):
        return self.connected and self.last_tick > 0 and time.monotonic() - self.last_tick < 45

    def publish(self, event: dict):
        for observer in self.observers:
            observer(event)
        for queue in self.listeners:
            if queue.full():
                queue.get_nowait()
            queue.put_nowait(event)

    async def subscribe(self, symbols):
        keys = set()
        for symbol in dict.fromkeys(symbols):
            item = await self.provider.instrument(symbol)
            if item:
                keys.add(item["instrument_key"])
                self.symbol_keys[symbol] = item["instrument_key"]
                self.symbol_keys[item["instrument_key"]] = item["instrument_key"]
        if len(set(self.references) | set(keys)) > 500:
            raise ProviderUnavailable(
                "SUBSCRIPTION_LIMIT",
                "This private development feed supports up to 500 instruments.",
            )
        self.references.update(keys)
        self.changed.set()
        if self.references and (self.task is None or self.task.done()):
            self.task = asyncio.create_task(self.run())

    async def unsubscribe(self, symbols):
        keys = {self.symbol_keys[symbol] for symbol in symbols if symbol in self.symbol_keys}
        for key in keys:
            if key in self.references:
                self.references[key] -= 1
                if self.references[key] <= 0:
                    self.references.pop(key, None)
        self.changed.set()
        if not self.references:
            await self.close()

    async def sync_subscriptions(self, socket):
        active = set()
        while True:
            self.changed.clear()
            desired = set(self.references)
            for method, keys in (("unsub", active - desired), ("sub", desired - active)):
                if keys:
                    await socket.send(
                        json.dumps(
                            {
                                "guid": str(uuid4()),
                                "method": method,
                                "data": {"mode": "ltpc", "instrumentKeys": sorted(keys)},
                            }
                        ).encode()
                    )
            active = desired
            await self.changed.wait()

    async def run(self):
        failures = 0
        while self.references:
            try:
                auth = await self.provider._request("/v3/feed/market-data-feed/authorize")
                uri = auth.get("data", {}).get("authorized_redirect_uri", "")
                parsed = urlparse(uri)
                if (
                    parsed.scheme != "wss"
                    or not parsed.hostname
                    or not parsed.hostname.endswith(".upstox.com")
                    or parsed.username
                    or parsed.password
                ):
                    raise ProviderUnavailable(
                        "INVALID_STREAM_URL", "Upstox returned an invalid stream destination."
                    )
                async with self.connector(
                    uri,
                    ping_interval=20,
                    ping_timeout=20,
                    close_timeout=5,
                    max_size=2 * 1024 * 1024,
                ) as socket:
                    self.connected = True
                    sender = asyncio.create_task(self.sync_subscriptions(socket))
                    self.publish(
                        {"type": "status", "data_status": "WAITING_FOR_TICK", "source": "Upstox"}
                    )
                    try:
                        async for raw in socket:
                            if not isinstance(raw, bytes):
                                continue
                            for tick in decode_ticks(raw):
                                if tick["instrument_id"] in self.references:
                                    if tick["data_status"] == "LIVE":
                                        self.last_tick = time.monotonic()
                                    failures = 0
                                    self.publish({"type": "quote", "data": tick})
                    finally:
                        sender.cancel()
                        await asyncio.gather(sender, return_exceptions=True)
            except asyncio.CancelledError:
                raise
            except Exception:
                # Never log a signed socket URI, provider body or auth header.
                self.publish(
                    {
                        "type": "status",
                        "data_status": "UNAVAILABLE",
                        "notice": "Personal feed disconnected; reconnecting with bounded backoff.",
                    }
                )
            finally:
                self.connected = False
                self.last_tick = 0.0
            if self.references:
                failures += 1
                await asyncio.sleep(min(30, 2 ** min(failures - 1, 5)) * random.uniform(0.8, 1.2))

    async def close(self):
        if self.task and self.task is not asyncio.current_task():
            self.task.cancel()
            await asyncio.gather(self.task, return_exceptions=True)
        self.task = None
        self.connected = False
        self.last_tick = 0.0
