"""Bounded process-local cache with shared in-flight work, never stale on failure."""

import asyncio
import copy
import time
from collections import OrderedDict
from collections.abc import Awaitable, Callable
from typing import Any


class AsyncTTLCache:
    def __init__(self, maxsize: int = 512, clock: Callable[[], float] = time.monotonic):
        self.maxsize = maxsize
        self.clock = clock
        self.values: OrderedDict[str, tuple[float, Any]] = OrderedDict()
        self.pending: dict[str, asyncio.Task] = {}

    async def get(self, key: str, ttl: float, loader: Callable[[], Awaitable[Any]]):
        cached = self.values.get(key)
        if cached and cached[0] > self.clock():
            self.values.move_to_end(key)
            return copy.deepcopy(cached[1])
        if key not in self.pending:

            async def run():
                try:
                    value = await loader()
                    # Unavailable/empty feeds must be retried, not frozen by a TTL.
                    if value is not None and value != []:
                        self.values[key] = (self.clock() + ttl, copy.deepcopy(value))
                        self.values.move_to_end(key)
                        while len(self.values) > self.maxsize:
                            self.values.popitem(last=False)
                    return value
                finally:
                    self.pending.pop(key, None)

            self.pending[key] = asyncio.create_task(run())
        # One disconnected browser must not cancel another caller's request.
        return copy.deepcopy(await asyncio.shield(self.pending[key]))
