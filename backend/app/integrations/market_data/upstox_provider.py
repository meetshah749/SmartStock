"""Read-only Upstox V3 personal-development adapter. No order endpoints exist here."""

import asyncio
import gzip
import json
import time
from datetime import date, datetime, timedelta, timezone
from urllib.parse import quote

import httpx

from app.core.config import settings
from app.integrations.market_data.async_cache import AsyncTTLCache
from app.integrations.market_data.base import BaseMarketDataProvider
from app.integrations.market_data.errors import ProviderUnavailable
from app.integrations.market_data.validation import number, timestamp, validate_candle
from app.market.equity_universe import INDIAN_EQUITY_UNIVERSE
from app.market.symbols import INDICES_CATALOG, normalize_symbol

MASTER_URL = "https://assets.upstox.com/market-quote/instruments/exchange/complete.json.gz"


class UpstoxProvider(BaseMarketDataProvider):
    def __init__(self, client: httpx.AsyncClient | None = None, token: str | None = None):
        self.token = settings.UPSTOX_ACCESS_TOKEN if token is None else token
        self.client = client or httpx.AsyncClient(base_url="https://api.upstox.com", timeout=12)
        self.cache = AsyncTTLCache()
        self._rate_lock = asyncio.Lock()
        self._next_request = 0.0
        self._failures = 0
        self._circuit_until = 0.0
        self._auth_failed = False
        self._last_timestamp = ""
        self.stream = None
        self._instrument_index = {}
        self._instrument_index_expires = 0.0
        self._instrument_index_lock = asyncio.Lock()

    def disabled_reason(self) -> str | None:
        if settings.MARKET_DATA_USAGE != "private" or settings.ENVIRONMENT == "production":
            return "Personal Upstox market data is disabled for public/production distribution."
        if not self.token:
            return "Upstox is not configured. Add UPSTOX_ACCESS_TOKEN to backend/.env; see docs/implementation/UPSTOX_SETUP.md."
        if self._auth_failed:
            return "Upstox authentication expired or was rejected. Replace the server-side token."
        return None

    def ensure_access(self):
        reason = self.disabled_reason()
        if reason:
            raise ProviderUnavailable("UPSTOX_UNAVAILABLE", reason)

    async def _request(self, path: str, params: dict | None = None) -> dict:
        self.ensure_access()
        if not path.startswith(
            (
                "/v3/market-quote/",
                "/v3/historical-candle/",
                "/v2/market/",
                "/v3/feed/market-data-feed/authorize",
            )
        ):
            raise ValueError("Not a permitted read-only market data endpoint")
        if time.monotonic() < self._circuit_until:
            raise ProviderUnavailable(
                "UPSTOX_CIRCUIT_OPEN", "Upstox is temporarily unavailable; retry shortly."
            )
        for attempt in range(3):
            response = None
            async with self._rate_lock:
                await asyncio.sleep(max(0, self._next_request - time.monotonic()))
                self._next_request = time.monotonic() + 1.0
            try:
                response = await self.client.get(
                    path,
                    params=params,
                    headers={"Authorization": f"Bearer {self.token}", "Accept": "application/json"},
                )
                if response.status_code in (401, 403):
                    self._auth_failed = True
                    raise ProviderUnavailable(
                        "UPSTOX_AUTH", "Upstox rejected the server token. Renew it in backend/.env."
                    )
                if response.status_code == 429 or response.status_code >= 500:
                    if attempt < 2:
                        retry = number(response.headers.get("Retry-After"))
                        await asyncio.sleep(min(8, max(2**attempt, retry or 0)))
                        continue
                    raise httpx.HTTPStatusError(
                        "Provider unavailable", request=response.request, response=response
                    )
                response.raise_for_status()
                payload = response.json()
                if not isinstance(payload, dict) or payload.get("status") != "success":
                    raise ValueError("Invalid Upstox response")
                self._failures = 0
                return payload
            except ProviderUnavailable:
                raise
            except (httpx.HTTPError, ValueError):
                if attempt < 2 and not (
                    response is not None
                    and 400 <= response.status_code < 500
                    and response.status_code != 429
                ):
                    await asyncio.sleep(2**attempt)
                    continue
                self._failures += 1
                if self._failures >= 3:
                    self._circuit_until = time.monotonic() + 30
                raise ProviderUnavailable(
                    "UPSTOX_REQUEST_FAILED",
                    "The Upstox market-data request failed. No substitute data was used.",
                ) from None
        raise AssertionError("Unreachable retry state")

    async def instruments(self) -> list[dict]:
        self.ensure_access()

        async def load():
            try:
                # The token belongs only on api.upstox.com, never on asset requests.
                response = await self.client.get(MASTER_URL, headers={"Accept": "application/json"})
                response.raise_for_status()
                raw = response.content
                if len(raw) > 32 * 1024 * 1024:
                    raise ValueError("Instrument master exceeds limit")
                raw = gzip.decompress(raw) if raw.startswith(b"\x1f\x8b") else raw
                rows = json.loads(raw)
                if not isinstance(rows, list):
                    raise ValueError("Invalid master")
                return [
                    row
                    for row in rows
                    if isinstance(row, dict)
                    and row.get("segment") in {"NSE_EQ", "BSE_EQ", "NSE_INDEX", "BSE_INDEX"}
                    and row.get("instrument_key")
                    and row.get("trading_symbol")
                ]
            except (httpx.HTTPError, ValueError, OSError):
                raise ProviderUnavailable(
                    "UPSTOX_INSTRUMENTS", "Upstox instrument metadata is unavailable."
                ) from None

        return await self.cache.get("master", 86400, load)

    async def instrument(self, symbol: str) -> dict | None:
        self.ensure_access()
        if self._instrument_index_expires <= self.cache.clock():
            async with self._instrument_index_lock:
                if self._instrument_index_expires <= self.cache.clock():
                    rows = await self.instruments()
                    index = {}
                    for row in rows:
                        index.setdefault("key:" + row["instrument_key"], row)
                        index.setdefault(
                            f"symbol:{row.get('exchange')}:{row['trading_symbol'].casefold()}", row
                        )
                    self._instrument_index = index
                    # Use the master's remaining TTL, not a second independent day.
                    master = self.cache.values.get("master")
                    self._instrument_index_expires = (
                        master[0] if master else self.cache.clock() + 86400 if rows else 0
                    )
        raw = symbol.strip()
        if "|" in raw:
            row = self._instrument_index.get("key:" + raw)
            return dict(row) if row else None
        normalized = normalize_symbol(raw)
        index_keys = {
            "NIFTY50": "NSE_INDEX|Nifty 50",
            "BANKNIFTY": "NSE_INDEX|Nifty Bank",
            "SENSEX": "BSE_INDEX|SENSEX",
        }
        if normalized in index_keys:
            row = self._instrument_index.get("key:" + index_keys[normalized])
            return dict(row) if row else None
        aliases = {"NIFTY50": "Nifty 50", "BANKNIFTY": "Nifty Bank", "SENSEX": "SENSEX"}
        target = aliases.get(normalized, normalized)
        segment = "BSE" if target.upper().endswith(".BO") else "NSE"
        target = target.removesuffix(".NS").removesuffix(".BO")
        row = self._instrument_index.get(f"symbol:{segment}:{target.casefold()}")
        return dict(row) if row else None

    @staticmethod
    def normalize_quote(row: dict, instrument: dict) -> dict:
        price = number(row.get("last_price"), positive=True)
        stamp = timestamp(row.get("timestamp")) or timestamp(row.get("last_trade_time"))
        if price is None or stamp is None:
            raise ValueError("Missing valid price/exchange timestamp")
        ohlc = row.get("ohlc") or {}
        previous = number(row.get("prev_close_price"), positive=True)
        # V3 index quotes can omit prev_close_price while supplying net_change
        # (last price minus previous close). Recover only from that provider field.
        if previous is None:
            net_change = number(row.get("net_change"))
            if net_change is not None:
                previous = number(price - net_change, positive=True)
        key = instrument["instrument_key"]
        exchange = instrument.get("exchange") or key.split("_")[0]
        return {
            "symbol": instrument["trading_symbol"],
            "company_name": instrument.get("name") or instrument["trading_symbol"],
            "exchange": exchange,
            "instrument_id": key,
            "provider_instrument_key": key,
            "isin": instrument.get("isin"),
            "currency": "INR",
            "timezone": "Asia/Kolkata",
            "sector": "Unknown",
            "price": price,
            "prev_close": previous,
            "change": round(price - previous, 4) if previous else None,
            "change_percent": round((price / previous - 1) * 100, 4) if previous else None,
            "open": number(ohlc.get("open"), positive=True),
            "high": number(ohlc.get("high"), positive=True),
            "low": number(ohlc.get("low"), positive=True),
            "volume": number(row.get("volume")),
            "timestamp": stamp,
            "retrieved_at": datetime.now(timezone.utc).isoformat(),
            "source": "Upstox",
            "data_status": "SNAPSHOT",
            "freshness": "TIMESTAMPED_SNAPSHOT",
            "is_live": False,
            "adjustment_status": "NOT_APPLICABLE_TO_QUOTE",
        }

    async def get_bulk_quotes(self, symbols: list[str]) -> list[dict]:
        self.ensure_access()
        unique = list(dict.fromkeys(symbols))
        instruments = [item for symbol in unique if (item := await self.instrument(symbol))]
        if not instruments:
            return []
        result = []
        for start in range(0, len(instruments), 500):
            batch = instruments[start : start + 500]
            keys = ",".join(sorted(item["instrument_key"] for item in batch))
            payload = await self.cache.get(
                "quotes:" + keys,
                5,
                lambda: self._request("/v3/market-quote/quotes", {"instrument_key": keys}),
            )
            data = payload.get("data", {})
            if not isinstance(data, dict):
                raise ProviderUnavailable(
                    "UPSTOX_INVALID_DATA", "Upstox returned an invalid quote response."
                )
            mapped = {
                row.get("instrument_token"): row for row in data.values() if isinstance(row, dict)
            }
            for instrument in batch:
                row = mapped.get(instrument["instrument_key"])
                if row:
                    try:
                        normalized = self.normalize_quote(row, instrument)
                        self._last_timestamp = normalized["timestamp"]
                        result.append(normalized)
                    except (ValueError, TypeError):
                        continue
        return result

    async def get_stock_quote(self, symbol: str):
        return next(iter(await self.get_bulk_quotes([symbol])), None)

    async def get_quote(self, symbol: str):
        return await self.get_stock_quote(symbol)

    async def search_stocks(self, query: str):
        q = query.strip().casefold()
        matches = [
            row
            for row in await self.instruments()
            if q in row["trading_symbol"].casefold() or q in str(row.get("name", "")).casefold()
        ]
        matches.sort(
            key=lambda row: (
                row["trading_symbol"].casefold() != q,
                row.get("exchange") != "NSE",
                row["trading_symbol"],
            )
        )
        return await self.get_bulk_quotes([row["instrument_key"] for row in matches[:10]])

    async def get_historical_prices(self, symbol: str, timeframe: str = "1D", **kwargs):
        instrument = await self.instrument(symbol)
        if not instrument:
            return []
        key = quote(instrument["instrument_key"], safe="")
        periods = {"1D": 1, "1W": 7, "1M": 31, "3M": 93, "6M": 186, "1Y": 366, "5Y": 1830}
        if timeframe not in periods:
            raise ValueError("Unsupported historical timeframe")
        end = (
            date.fromisoformat(str(kwargs["end"]))
            if kwargs.get("end")
            else datetime.now(timezone(timedelta(hours=5, minutes=30))).date()
        )
        start = (
            date.fromisoformat(str(kwargs["start"]))
            if kwargs.get("start")
            else end - timedelta(days=periods[timeframe])
        )
        if start > end or (end - start).days > 3653:
            raise ValueError("Invalid historical date range")
        path = f"/v3/historical-candle/{key}/days/1/{end}/{start}"
        if timeframe == "1D" and not kwargs:
            path = f"/v3/historical-candle/intraday/{key}/minutes/5"
        payload = await self.cache.get("history:" + path, 300, lambda: self._request(path))
        rows = payload.get("data", {}).get("candles", [])
        if not isinstance(rows, list):
            raise ProviderUnavailable("UPSTOX_INVALID_DATA", "Invalid historical data response.")
        normalized = {}
        for row in rows:
            if not isinstance(row, list) or len(row) < 6:
                continue
            stamp = timestamp(row[0])
            bar = dict(zip(("open", "high", "low", "close", "volume"), row[1:6]))
            bar.update(
                timestamp=stamp,
                time_label=stamp,
                source="Upstox",
                data_status="HISTORICAL",
                instrument_id=instrument["instrument_key"],
                currency="INR",
                timezone="Asia/Kolkata",
                adjustment_status="UNVERIFIED",
                bar_interval="5m" if timeframe == "1D" and not kwargs else "1d",
                retrieved_at=datetime.now(timezone.utc).isoformat(),
            )
            if validate_candle(bar):
                normalized[stamp] = bar
        return [normalized[key] for key in sorted(normalized)]

    async def get_market_indices(self):
        result = await self.get_bulk_quotes(list(INDICES_CATALOG))
        return [{**row, "name": row["company_name"]} for row in result]

    async def get_company_info(self, symbol: str):
        item = await self.instrument(symbol)
        if not item:
            return None
        directory = INDIAN_EQUITY_UNIVERSE.get(item["trading_symbol"], {})
        return {
            "symbol": item["trading_symbol"],
            "company_name": item.get("name"),
            "exchange": item.get("exchange"),
            "isin": item.get("isin"),
            "provider_instrument_key": item["instrument_key"],
            "currency": "INR",
            "sector": directory.get("sector", "Unknown"),
            "industry": directory.get("industry"),
            "classification_source": "SmartStock company directory" if directory else None,
            "source": "Upstox instrument master",
        }

    async def get_market_status(self):
        reason = self.disabled_reason()
        if reason:
            return {
                "market_status": "UNKNOWN",
                "is_trading_active": False,
                "provider_name": "Upstox",
                "provider_status": "UNCONFIGURED",
                "data_status": "UNAVAILABLE",
                "notice": reason,
                "time_formatted": datetime.now(timezone.utc).isoformat(),
            }
        payload = await self.cache.get(
            "exchange-status", 30, lambda: self._request("/v2/market/status/NSE")
        )
        data = payload.get("data", {})
        return {
            "market_status": data.get("status", "UNKNOWN"),
            "is_trading_active": data.get("status") == "NORMAL_OPEN",
            "timestamp": timestamp(data.get("last_updated")),
            "provider_name": "Upstox",
            "provider_status": self.provider_status(),
            "data_status": "PROVIDER_STATUS",
            "timezone": "Asia/Kolkata",
            "time_formatted": datetime.now(timezone.utc).isoformat(),
        }

    async def get_market_holidays(self):
        return await self.cache.get("holidays", 21600, lambda: self._request("/v2/market/holidays"))

    def provider_name(self):
        return "Upstox"

    def provider_status(self):
        return (
            "UNCONFIGURED"
            if self.disabled_reason()
            else "LIVE"
            if self.is_live_provider()
            else "CONFIGURED_SNAPSHOTS"
        )

    def is_live_provider(self):
        return self.stream is not None and self.stream.is_fresh()

    def get_latest_timestamp(self):
        return self._last_timestamp

    async def subscribe_realtime(self, symbols):
        self.ensure_access()
        if self.stream is None:
            from app.integrations.market_data.upstox_stream import UpstoxStream

            self.stream = UpstoxStream(self)
        await self.stream.subscribe(symbols)

    async def unsubscribe_realtime(self, symbols):
        if self.stream:
            await self.stream.unsubscribe(symbols)

    async def close(self):
        if self.stream:
            await self.stream.close()
        await self.client.aclose()
