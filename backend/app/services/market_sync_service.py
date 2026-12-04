"""Process-local market state, bounded replay, and shared provider work.

One worker owns one feed. Versions deliberately change on restart: clients then
reconcile a bounded subscription snapshot rather than trusting another worker's log.
"""

import asyncio
import hashlib
import json
from collections import deque
from datetime import datetime, timezone
from uuid import uuid4

from fastapi import HTTPException

from app.integrations.market_data.async_cache import AsyncTTLCache
from app.integrations.market_data.upstox_provider import UpstoxProvider
from app.market.equity_universe import INDIAN_EQUITY_UNIVERSE, list_indian_equities

DIRECTORY_VERSION = hashlib.sha256(
    json.dumps(list_indian_equities(), sort_keys=True).encode()
).hexdigest()[:16]


def catalog(q="", exchange="ALL", sort="symbol", cursor=None, limit=10):
    query = q.strip().casefold()
    rows = [
        {**row, "instrument_id": "NSE:" + row["symbol"]}
        for row in list_indian_equities()
        if (exchange == "ALL" or exchange in row["listing_exchanges"])
        and (
            not query
            or query
            in " ".join(
                str(row.get(field, ""))
                for field in ("symbol", "company_name", "sector", "industry")
            ).casefold()
        )
    ]
    rows.sort(key=lambda row: (row[sort].casefold(), row["symbol"]))
    fingerprint = hashlib.sha256(
        f"{DIRECTORY_VERSION}:{query}:{exchange}:{sort}".encode()
    ).hexdigest()[:16]
    start = 0
    if cursor:
        try:
            version, last = cursor.split(":", 1)
            if version != fingerprint:
                raise ValueError
            start = next(i + 1 for i, row in enumerate(rows) if row["symbol"] == last)
        except (ValueError, StopIteration):
            raise HTTPException(409, "Directory cursor expired; restart pagination.") from None
    page = rows[start : start + limit]
    return {
        "records": page,
        "total": len(rows),
        "directory_version": DIRECTORY_VERSION,
        "next_cursor": f"{fingerprint}:{page[-1]['symbol']}"
        if page and start + limit < len(rows)
        else None,
    }


class MarketHub:
    def __init__(self, provider):
        self.provider = provider
        self.version = DIRECTORY_VERSION + ":" + uuid4().hex
        self.sequence = 0
        self.records = {}
        self.events = deque(maxlen=2000)
        self.cache = AsyncTTLCache(maxsize=512)
        self.refresh_lock = asyncio.Lock()
        self.stream_users = 0
        self.releases = set()
        self.status = {"market_status": "UNKNOWN"}
        self.failed = False

    def ingest(self, row):
        symbol = row.get("symbol")
        if not symbol or not isinstance(row.get("price"), (int, float)):
            return
        row = {**row, "instrument_id": "NSE:" + symbol}
        old = self.records.get(symbol, {})
        if old.get("timestamp", "") > row.get("timestamp", ""):
            return
        changed = {
            key: value
            for key, value in row.items()
            if key not in {"received_at", "retrieved_at"} and old.get(key) != value
        }
        if not changed:
            return
        self.sequence += 1
        self.records[symbol] = {**old, **row}
        self.events.append(
            {
                "sequence": self.sequence,
                "symbol": symbol,
                "fields": {**changed, "instrument_id": row["instrument_id"]},
            }
        )

    def tick(self, event):
        if event.get("type") != "quote":
            return
        tick = event["data"]
        key = tick["instrument_id"]
        targets = {
            symbol
            for symbol, row in self.records.items()
            if row.get("provider_instrument_key") == key
        }
        if isinstance(self.provider, UpstoxProvider) and self.provider.stream:
            targets.update(
                symbol
                for symbol, instrument in self.provider.stream.symbol_keys.items()
                if instrument == key and symbol in INDIAN_EQUITY_UNIVERSE
            )
        for symbol in targets:
            # Streaming must bootstrap a quote even if the initial REST snapshot
            # failed. Catalogue metadata supplies identity, never a replacement price.
            old = self.records.get(symbol, INDIAN_EQUITY_UNIVERSE.get(symbol, {}))
            previous = tick.get("prev_close")
            self.ingest(
                {
                    **old,
                    **tick,
                    "symbol": symbol,
                    "provider_instrument_key": key,
                    "change": tick["price"] - previous if previous else None,
                    "change_percent": round((tick["price"] / previous - 1) * 100, 4)
                    if previous
                    else None,
                }
            )
            self.failed = False

    async def refresh(self, symbols):
        # Per-instrument TTLs also deduplicate overlapping page/tab subscriptions.
        async with self.refresh_lock:
            missing = [
                s
                for s in symbols
                if not ((entry := self.cache.values.get(s)) and entry[0] > self.cache.clock())
            ]
            if not missing:
                return
            try:
                rows = await asyncio.wait_for(self.provider.get_bulk_quotes(missing), 18)
                for row in rows:
                    self.ingest(row)
                self.failed = not bool(rows)
            except Exception:
                self.failed = True
            # Failed requests have a cooldown too; do not hammer an unavailable feed.
            for symbol in missing:
                self.cache.values[symbol] = (self.cache.clock() + 30, True)
            while len(self.cache.values) > self.cache.maxsize:
                self.cache.values.popitem(last=False)

    async def market_status(self):
        async def load():
            try:
                self.status = await asyncio.wait_for(self.provider.get_market_status(), 8)
            except Exception:
                self.status = {"market_status": "UNKNOWN"}
            return self.status

        return await self.cache.get("_status", 30, load)

    def changes(self, symbols, version, since):
        reset = (
            version != self.version
            or since > self.sequence
            or since < 0
            or (bool(self.events) and since < self.events[0]["sequence"] - 1)
        )
        selected = set(symbols)
        return {
            "version": self.version,
            "from_sequence": since,
            "sequence": self.sequence,
            "reset": reset,
            "reconciliation_required": reset or since != self.sequence,
            "records": [self.records[s] for s in symbols if s in self.records] if reset else [],
            "updates": [
                event
                for event in self.events
                if event["sequence"] > since and event["symbol"] in selected
            ]
            if not reset
            else [],
            "provider": self.provider.provider_name(),
            "provider_status": self.provider.provider_status(),
            "market_status": self.status.get("market_status", "UNKNOWN"),
            "transport_healthy": True,
            "provider_unavailable": self.failed,
            "server_time": datetime.now(timezone.utc).isoformat(),
        }

    async def subscribe(self, symbols):
        if isinstance(self.provider, UpstoxProvider):
            await self.provider.subscribe_realtime(symbols)
            self.provider.stream.observers.add(self.tick)
            self.stream_users += 1

    async def unsubscribe(self, symbols):
        if isinstance(self.provider, UpstoxProvider) and self.provider.stream:
            self.stream_users -= 1

            # Keep the upstream alive during short navigation/reconnect gaps.
            async def release():
                try:
                    await asyncio.sleep(5)
                    await self.provider.unsubscribe_realtime(symbols)
                    if self.stream_users == 0:
                        self.provider.stream.observers.discard(self.tick)
                finally:
                    self.releases.discard(asyncio.current_task())

            self.releases.add(asyncio.create_task(release()))

    async def close(self):
        tasks = list(self.releases)
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)


def get_market_hub(provider):
    if not hasattr(provider, "market_hub"):
        provider.market_hub = MarketHub(provider)
    return provider.market_hub
