import asyncio
import json
import logging
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

import yfinance as yf

from app.integrations.market_data.async_cache import AsyncTTLCache
from app.integrations.market_data.base import BaseMarketDataProvider
from app.integrations.market_data.validation import number, timestamp, validate_candle
from app.market.equity_universe import INDIAN_EQUITY_UNIVERSE
from app.market.session_calendar import get_market_status
from app.market.symbols import INDICES_CATALOG, INSTRUMENT_CATALOG, normalize_symbol

logger = logging.getLogger(__name__)


class YahooFinanceProvider(BaseMarketDataProvider):
    """Personal-research snapshots; timing/redistribution entitlements are unverified."""

    def __init__(self):
        self.cache = AsyncTTLCache()
        self._latest_timestamp = ""

    def is_live_provider(self) -> bool:
        return False

    def provider_name(self) -> str:
        return "Yahoo Finance"

    def provider_status(self) -> str:
        return "SNAPSHOT_UNVERIFIED_DELAY"

    def get_latest_timestamp(self) -> str:
        return self._latest_timestamp

    @staticmethod
    def map_symbol(symbol: str) -> str:
        raw = symbol.strip().upper()
        if raw.endswith((".NS", ".BO")) or raw.startswith("^"):
            return raw
        canonical = normalize_symbol(symbol)
        if canonical in INSTRUMENT_CATALOG:
            return f"{canonical}.NS"
        if canonical in INDIAN_EQUITY_UNIVERSE:
            return f"{canonical}.NS"
        if canonical == "NIFTY50":
            return "^NSEI"
        if canonical == "SENSEX":
            return "^BSESN"
        if canonical == "BANKNIFTY":
            return "^NSEBANK"
        return canonical.upper()

    @staticmethod
    def _coerce_float(value: Any, default: float = 0.0) -> float:
        try:
            return float(value)
        except (TypeError, ValueError):
            return default

    async def _fetch_ticker(self, symbol: str):
        return await asyncio.to_thread(yf.Ticker, symbol)

    async def search_stocks(self, query: str) -> List[Dict[str, Any]]:
        norm = normalize_symbol(query)
        q_lower = query.lower().strip()
        if norm.endswith((".NS", ".BO")):
            quote = await self.get_stock_quote(norm)
            return [quote] if quote else []

        candidates: dict[str, tuple[int, str]] = {}
        matches: List[Dict[str, Any]] = []
        directory = {**INDIAN_EQUITY_UNIVERSE, **INSTRUMENT_CATALOG}
        for symbol, info in directory.items():
            symbol_lower = symbol.lower()
            company_lower = info["company_name"].lower()
            if q_lower == symbol_lower or norm.upper() == symbol:
                score = 0
            elif symbol_lower.startswith(q_lower) and len(q_lower) >= 2:
                score = 1
            elif company_lower.startswith(q_lower):
                score = 2
            elif len(q_lower) >= 2 and (q_lower in symbol_lower or q_lower in company_lower):
                score = 3
            elif len(q_lower) >= 3 and q_lower in info.get("sector", "").lower():
                score = 4
            else:
                continue
            candidates[symbol] = (score, symbol)

        if candidates:
            selected = [symbol for _, symbol in sorted(candidates.values())[:10]]
            semaphore = asyncio.Semaphore(8)

            async def fetch_quote(symbol: str):
                async with semaphore:
                    return await self.get_stock_quote(symbol)

            quotes = await asyncio.gather(
                *(fetch_quote(symbol) for symbol in selected), return_exceptions=True
            )
            matches = [item for item in quotes if isinstance(item, dict)]
            if matches:
                return matches

        # Resolve stocks beyond the small local Indian-equity catalog using Yahoo's
        # search index. This returns exchange-qualified symbols and avoids guessing
        # a ticker from a company name.
        try:
            search = await asyncio.to_thread(lambda: yf.Search(query, max_results=8, news_count=0))
            candidates = getattr(search, "quotes", None) or []
            for item in candidates:
                if item.get("quoteType") not in (None, "EQUITY", "ETF"):
                    continue
                symbol = item.get("symbol")
                if not symbol:
                    continue
                quote = await self.get_stock_quote(symbol)
                if quote:
                    quote["company_name"] = (
                        item.get("longname") or item.get("shortname") or quote["company_name"]
                    )
                    matches.append(quote)
                if len(matches) >= 5:
                    break
        except Exception as exc:
            logger.warning("Yahoo Finance stock search failed for %r: %s", query, exc)

        return matches

    async def get_stock_quote(self, symbol: str) -> Optional[Dict[str, Any]]:
        canonical = normalize_symbol(symbol)
        return await self.cache.get("quote:" + canonical, 15, lambda: self._load_quote(canonical))

    async def _load_quote(self, canonical: str) -> Optional[Dict[str, Any]]:
        yf_symbol = self.map_symbol(canonical)
        ticker = await self._fetch_ticker(yf_symbol)
        company = INSTRUMENT_CATALOG.get(canonical) or INDIAN_EQUITY_UNIVERSE.get(canonical, {})
        try:

            def snapshot():
                try:
                    fast = dict(ticker.fast_info)
                except Exception:
                    fast = {}
                # All lazy yfinance property access stays off the event loop.
                if not fast or not company:
                    return {**dict(ticker.info or {}), **fast}
                return fast

            combined = await asyncio.wait_for(asyncio.to_thread(snapshot), timeout=10)
            price = number(
                combined.get("lastPrice")
                or combined.get("regularMarketPrice")
                or combined.get("currentPrice"),
                positive=True,
            )
            if price is None:
                return None
            venue = (
                "NSE"
                if yf_symbol.endswith(".NS")
                else "BSE"
                if yf_symbol.endswith(".BO")
                else combined.get("exchange") or company.get("exchange") or "UNKNOWN"
            )
            currency = combined.get("currency") or (
                "INR" if venue in {"NSE", "BSE"} else company.get("currency")
            )
            if not currency:
                return None
            previous = number(
                combined.get("regularMarketPreviousClose") or combined.get("previousClose"),
                positive=True,
            )
            stamp = timestamp(combined.get("regularMarketTime"))
            if stamp:
                self._latest_timestamp = stamp
            retrieved = datetime.now(timezone.utc).isoformat()
            return {
                "symbol": canonical,
                "instrument_id": f"{venue}:{yf_symbol}",
                "provider_instrument_key": yf_symbol,
                "company_name": company.get("company_name")
                or combined.get("longName")
                or canonical,
                "exchange": venue,
                "isin": company.get("isin"),
                "timezone": "Asia/Kolkata"
                if venue in {"NSE", "BSE"}
                else combined.get("exchangeTimezoneName"),
                "sector": company.get("sector") or combined.get("sector") or "Unknown",
                "price": price,
                "currency": currency,
                "change": round(price - previous, 4) if previous else None,
                "change_percent": round((price / previous - 1) * 100, 4) if previous else None,
                "open": number(
                    combined.get("open") or combined.get("regularMarketOpen"), positive=True
                ),
                "high": number(
                    combined.get("dayHigh") or combined.get("regularMarketDayHigh"), positive=True
                ),
                "low": number(
                    combined.get("dayLow") or combined.get("regularMarketDayLow"), positive=True
                ),
                "prev_close": previous,
                "volume": number(combined.get("lastVolume") or combined.get("regularMarketVolume")),
                "high_52w": number(combined.get("fiftyTwoWeekHigh"), positive=True),
                "low_52w": number(combined.get("fiftyTwoWeekLow"), positive=True),
                "timestamp": stamp,
                "retrieved_at": retrieved,
                "source": "Yahoo Finance",
                "data_status": "SNAPSHOT_UNVERIFIED_DELAY",
                "is_live": False,
                "freshness": "UNKNOWN" if stamp is None else "TIMESTAMPED_SNAPSHOT",
                "adjustment_status": "NOT_APPLICABLE_TO_QUOTE",
            }
        except Exception:
            logger.warning("Yahoo Finance quote unavailable for %s", yf_symbol)
            return None

    async def get_quote(self, symbol: str) -> Optional[Dict[str, Any]]:
        return await self.get_stock_quote(symbol)

    async def get_historical_prices(
        self, symbol: str, timeframe: str = "1D", **kwargs
    ) -> List[Dict[str, Any]]:
        key = json.dumps([symbol, timeframe, kwargs], sort_keys=True, default=str)
        return await self.cache.get(
            "history:" + key, 300, lambda: self._load_history(symbol, timeframe, **kwargs)
        )

    async def _load_history(self, symbol: str, timeframe: str = "1D", **kwargs):
        canonical = normalize_symbol(symbol)
        yf_symbol = self.map_symbol(canonical)
        ticker = await self._fetch_ticker(yf_symbol)

        mapping = {
            "1D": ("5d", "1m"),
            "1W": ("5d", "15m"),
            "1M": ("1mo", "1d"),
            "3M": ("3mo", "1d"),
            "6M": ("6mo", "1d"),
            "1Y": ("1y", "1d"),
            "5Y": ("5y", "1wk"),
        }
        period, interval = mapping.get(timeframe.upper(), ("1mo", "1d"))
        start = kwargs.get("start")
        end = kwargs.get("end")

        try:
            if start is not None and end is not None:
                # Date-bounded daily history is used by backtests. Yahoo's `end`
                # is exclusive; callers should pass the day after the requested end.
                hist = await asyncio.to_thread(
                    lambda: ticker.history(start=start, end=end, interval="1d", auto_adjust=True)
                )
            else:
                hist = await asyncio.to_thread(
                    lambda: ticker.history(period=period, interval=interval, auto_adjust=True)
                )
            if hist is None or hist.empty:
                return []

            bars: List[Dict[str, Any]] = []
            frame = hist.reset_index()
            for _, row in frame.iterrows():
                timestamp = row.iloc[0]
                bars.append(
                    {
                        "timestamp": timestamp.isoformat()
                        if hasattr(timestamp, "isoformat")
                        else str(timestamp),
                        "time_label": timestamp.strftime("%Y-%m-%d %H:%M")
                        if hasattr(timestamp, "strftime")
                        else str(timestamp),
                        "open": float(row.get("Open", 0.0) or 0.0),
                        "high": float(row.get("High", 0.0) or 0.0),
                        "low": float(row.get("Low", 0.0) or 0.0),
                        "close": float(row.get("Close", 0.0) or 0.0),
                        "volume": int(row.get("Volume", 0) or 0),
                        "data_status": "HISTORICAL",
                        "adjustment_status": "PROVIDER_AUTO_ADJUSTED",
                        "bar_interval": "1d" if start is not None and end is not None else interval,
                        "provider_instrument_key": yf_symbol,
                        "retrieved_at": datetime.now(timezone.utc).isoformat(),
                        "source": "Yahoo Finance",
                    }
                )
            return sorted(
                (bar for bar in bars if validate_candle(bar)), key=lambda bar: bar["timestamp"]
            )
        except Exception as exc:
            logger.warning("Yahoo Finance historical fetch failed for %s: %s", yf_symbol, exc)
            return []

    async def get_market_indices(self) -> List[Dict[str, Any]]:
        quotes = await self.get_bulk_quotes(list(INDICES_CATALOG))
        return [
            {
                **quote,
                "name": INDICES_CATALOG[quote["symbol"]]["canonical_name"],
                "exchange": INDICES_CATALOG[quote["symbol"]]["exchange"],
            }
            for quote in quotes
        ]

    async def get_company_info(self, symbol: str) -> Optional[Dict[str, Any]]:
        canonical = normalize_symbol(symbol)
        info = INSTRUMENT_CATALOG.get(canonical) or INDIAN_EQUITY_UNIVERSE.get(canonical)
        if info:
            return {
                "symbol": info.get("symbol", canonical),
                "company_name": info.get("company_name", canonical),
                "exchange": info.get("exchange", "NSE"),
                "sector": info.get("sector", "Unknown"),
                "industry": info.get("industry"),
                "isin": info.get("isin"),
                "currency": info.get("currency", "INR"),
                "high_52w": info.get("high_52w"),
                "low_52w": info.get("low_52w"),
                "description": info.get("description"),
                "source": info.get("source", "SmartStock company directory"),
            }

        ticker = await self._fetch_ticker(self.map_symbol(canonical))
        try:
            vendor = await asyncio.to_thread(lambda: ticker.info)
        except Exception as exc:
            logger.info("Yahoo Finance company details unavailable for %s: %s", canonical, exc)
            return None
        if not vendor or not (vendor.get("longName") or vendor.get("shortName")):
            return None
        return {
            "symbol": canonical,
            "company_name": vendor.get("longName") or vendor.get("shortName") or canonical,
            "exchange": vendor.get("fullExchangeName") or vendor.get("exchange"),
            "sector": vendor.get("sector"),
            "industry": vendor.get("industry"),
            "currency": vendor.get("currency"),
            "description": vendor.get("longBusinessSummary"),
            "website": vendor.get("website"),
            "source": "Yahoo Finance",
        }

    async def get_fundamental_data(self, symbol: str) -> Optional[Dict[str, Any]]:
        """Return vendor-reported fundamental metrics when Yahoo makes them available."""
        canonical = normalize_symbol(symbol)
        ticker = await self._fetch_ticker(self.map_symbol(canonical))
        try:
            info = await asyncio.to_thread(lambda: ticker.info)
        except Exception as exc:
            logger.warning("Yahoo Finance fundamentals unavailable for %s: %s", canonical, exc)
            return None

        fields = {
            "market_cap": "marketCap",
            "trailing_pe": "trailingPE",
            "forward_pe": "forwardPE",
            "earnings_per_share": "trailingEps",
            "book_value_per_share": "bookValue",
            "price_to_book": "priceToBook",
            "dividend_yield": "dividendYield",
            "beta": "beta",
            "revenue": "totalRevenue",
            "revenue_growth": "revenueGrowth",
            "net_income": "netIncomeToCommon",
            "profit_margin": "profitMargins",
            "debt_to_equity": "debtToEquity",
            "return_on_equity": "returnOnEquity",
        }
        metrics: Dict[str, Any] = {
            key: info.get(vendor_key)
            for key, vendor_key in fields.items()
            if info.get(vendor_key) is not None
        }
        # Yahoo's dividendYield may arrive as a fraction (0.0183) or percentage
        # points (1.83, and sometimes 0.42). Normalize common percent-point
        # payloads; exclude implausible yield values from reports.
        if metrics.get("dividend_yield") is not None and metrics["dividend_yield"] > 0.1:
            metrics["dividend_yield"] = metrics["dividend_yield"] / 100
        if metrics.get("dividend_yield") is not None and not 0 <= metrics["dividend_yield"] <= 1:
            metrics.pop("dividend_yield")
        if not metrics:
            return None
        return {
            "metrics": metrics,
            "source": "Yahoo Finance",
            "retrieved_at": datetime.now(timezone.utc).isoformat(),
        }

    async def get_market_status(self) -> Dict[str, Any]:
        return {
            **get_market_status(provider_is_live=False, provider_name="Yahoo Finance"),
            "provider_status": self.provider_status(),
            "data_status": "SNAPSHOT_UNVERIFIED_DELAY",
            "notice": "Private-research snapshots. Delay and current exchange status are unverified.",
        }

    async def subscribe_realtime(self, symbols: List[str]) -> None:
        return None

    async def unsubscribe_realtime(self, symbols: List[str]) -> None:
        return None
