"""No upstream connection: synthetic wire payloads and controlled stream tasks."""

import asyncio
import json
import time
from datetime import datetime, timezone
from unittest.mock import AsyncMock

import pytest

from app.integrations.market_data.upstox_proto import MarketDataFeedV3_pb2 as wire
from app.integrations.market_data.upstox_stream import UpstoxStream, decode_ticks


def test_wire_decoder_rejects_unset_and_invalid_prices_and_marks_stale():
    message = wire.FeedResponse()
    message.feeds["unset"].SetInParent()
    message.feeds["invalid"].ltpc.ltp = float("nan")
    message.feeds["stale"].ltpc.ltp = 100
    message.feeds["stale"].ltpc.ltt = 1700000000000
    message.feeds["fresh"].ltpc.ltp = 123
    message.feeds["fresh"].ltpc.ltt = int(datetime.now(timezone.utc).timestamp() * 1000)
    ticks = {tick["instrument_id"]: tick for tick in decode_ticks(message.SerializeToString())}
    assert set(ticks) == {"stale", "fresh"}
    assert ticks["stale"]["data_status"] == "STALE"
    assert ticks["fresh"]["data_status"] == "LIVE"
    assert ticks["fresh"]["prev_close"] is None


@pytest.mark.asyncio
async def test_aliases_count_once_per_subscriber_and_last_unsubscribe_closes():
    provider = AsyncMock()
    provider.instrument.return_value = {"instrument_key": "NSE_EQ|FIXTURE"}
    stream = UpstoxStream(provider)
    started = asyncio.Event()

    async def controlled_run():
        started.set()
        await asyncio.Future()

    stream.run = controlled_run
    await stream.subscribe(["TEST", "TEST.NS", "TEST"])
    task = stream.task
    await started.wait()
    await stream.subscribe(["TEST"])
    assert stream.task is task
    assert stream.references == {"NSE_EQ|FIXTURE": 2}
    await stream.unsubscribe(["TEST", "TEST.NS"])
    assert stream.references == {"NSE_EQ|FIXTURE": 1}
    await stream.unsubscribe(["TEST"])
    assert stream.references == {}
    assert task.cancelled()
    assert stream.task is None
    assert not stream.is_fresh()


def test_freshness_and_bounded_fanout():
    stream = UpstoxStream(None)
    queue = asyncio.Queue(maxsize=1)
    stream.listeners.add(queue)
    stream.publish({"sequence": 1})
    stream.publish({"sequence": 2})
    assert queue.get_nowait() == {"sequence": 2}
    stream.connected = True
    stream.last_tick = time.monotonic()
    assert stream.is_fresh()
    stream.last_tick -= 46
    assert not stream.is_fresh()


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "uri",
    [
        "ws://feed.upstox.com",
        "wss://upstox.com.attacker.test",
        "wss://user:secret@feed.upstox.com",
        "https://feed.upstox.com",
    ],
)
async def test_untrusted_authorization_destination_never_connects(uri):
    provider = AsyncMock()
    provider._request.return_value = {"data": {"authorized_redirect_uri": uri}}
    connector = AsyncMock()
    stream = UpstoxStream(provider, connector=connector)
    stream.references["NSE_EQ|FIXTURE"] = 1

    def stop_after_status(event):
        assert event["data_status"] == "UNAVAILABLE"
        assert uri not in str(event)
        stream.references.clear()

    stream.publish = stop_after_status
    await stream.run()
    connector.assert_not_called()
    assert not stream.connected


@pytest.mark.asyncio
async def test_subscription_deltas_and_reconnect_resubscribe():
    stream = UpstoxStream(None)
    stream.references["NSE_EQ|A"] = 2
    socket = AsyncMock()
    sent = asyncio.Queue()

    async def capture(raw):
        await sent.put(json.loads(raw))

    socket.send.side_effect = capture
    task = asyncio.create_task(stream.sync_subscriptions(socket))
    try:
        first = await asyncio.wait_for(sent.get(), 1)
        assert first["method"] == "sub"
        assert first["data"] == {"mode": "ltpc", "instrumentKeys": ["NSE_EQ|A"]}
        stream.references["NSE_EQ|B"] = 1
        stream.changed.set()
        added = await asyncio.wait_for(sent.get(), 1)
        assert added["data"]["instrumentKeys"] == ["NSE_EQ|B"]
        stream.references.pop("NSE_EQ|A")
        stream.changed.set()
        removed = await asyncio.wait_for(sent.get(), 1)
        assert removed["method"] == "unsub"
        assert removed["data"]["instrumentKeys"] == ["NSE_EQ|A"]
    finally:
        task.cancel()
        await asyncio.gather(task, return_exceptions=True)
    task = asyncio.create_task(stream.sync_subscriptions(socket))
    try:
        restored = await asyncio.wait_for(sent.get(), 1)
        assert restored["method"] == "sub"
        assert restored["data"]["instrumentKeys"] == ["NSE_EQ|B"]
    finally:
        task.cancel()
        await asyncio.gather(task, return_exceptions=True)
