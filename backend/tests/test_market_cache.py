import asyncio
from unittest.mock import AsyncMock

import pytest

from app.integrations.market_data.async_cache import AsyncTTLCache


@pytest.mark.asyncio
async def test_cache_shares_work_survives_cancel_and_returns_independent_values():
    cache = AsyncTTLCache()
    entered, release = asyncio.Event(), asyncio.Event()

    async def load():
        entered.set()
        await release.wait()
        return {"price": 100}

    loader = AsyncMock(side_effect=load)
    first = asyncio.create_task(cache.get("fixture", 5, loader))
    await entered.wait()
    second = asyncio.create_task(cache.get("fixture", 5, loader))
    first.cancel()
    with pytest.raises(asyncio.CancelledError):
        await first
    release.set()
    value = await second
    value["price"] = 999
    assert await cache.get("fixture", 5, loader) == {"price": 100}
    assert loader.await_count == 1


@pytest.mark.asyncio
async def test_cache_expiry_eviction_and_failure_retry():
    clock = [0]
    cache = AsyncTTLCache(maxsize=1, clock=lambda: clock[0])
    loader = AsyncMock(
        side_effect=[
            {"price": 100},
            {"price": 101},
            None,
            [],
            RuntimeError("Fixture failure"),
            {"price": 102},
        ]
    )
    assert await cache.get("one", 5, loader) == {"price": 100}
    clock[0] = 6
    assert await cache.get("one", 5, loader) == {"price": 101}
    assert await cache.get("two", 5, loader) is None
    assert await cache.get("two", 5, loader) == []
    with pytest.raises(RuntimeError):
        await cache.get("two", 5, loader)
    assert await cache.get("two", 5, loader) == {"price": 102}
    assert list(cache.values) == ["two"]
    assert cache.pending == {}
