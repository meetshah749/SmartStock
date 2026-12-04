import asyncio
from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional


class BaseMarketDataProvider(ABC):
    """Shared quote/history interface; optional capabilities are reported separately."""

    async def get_bulk_quotes(self, symbols: List[str]) -> List[Dict[str, Any]]:
        """Bounded fallback; adapters can override with a native bulk endpoint."""
        semaphore = asyncio.Semaphore(4)

        async def quote(symbol):
            async with semaphore:
                return await asyncio.wait_for(self.get_stock_quote(symbol), timeout=12)

        rows = await asyncio.gather(
            *(quote(symbol) for symbol in dict.fromkeys(symbols)), return_exceptions=True
        )
        return [row for row in rows if isinstance(row, dict)]

    def capabilities(self) -> Dict[str, bool]:
        return {
            "quotes": True,
            "history": True,
            "corporate_actions": False,
            "earnings_calendar": False,
            "exchange_breadth": False,
            "licensed_streaming": False,
        }

    @abstractmethod
    async def search_stocks(self, query: str) -> List[Dict[str, Any]]:
        """Search stocks by ticker symbol or company name."""
        pass

    @abstractmethod
    async def get_stock_quote(self, symbol: str) -> Optional[Dict[str, Any]]:
        """Get quote details including LTP, OHLC, volume, timestamp, source, and data_status."""
        pass

    @abstractmethod
    async def get_quote(self, symbol: str) -> Optional[Dict[str, Any]]:
        """Alias for get_stock_quote."""
        pass

    @abstractmethod
    async def get_historical_prices(
        self, symbol: str, timeframe: str = "1D", **kwargs
    ) -> List[Dict[str, Any]]:
        """Get verified OHLCV historical time series bars."""
        pass

    @abstractmethod
    async def get_market_indices(self) -> List[Dict[str, Any]]:
        """Get status of major market indices (NIFTY 50, SENSEX, BANKNIFTY)."""
        pass

    @abstractmethod
    async def get_company_info(self, symbol: str) -> Optional[Dict[str, Any]]:
        """Get detailed company information, sector, and exchange details."""
        pass

    @abstractmethod
    async def get_market_status(self) -> Dict[str, Any]:
        """Get exchange operating phase (MARKET OPEN, CLOSED, PRE-OPEN, etc.)."""
        pass

    @abstractmethod
    def get_latest_timestamp(self) -> str:
        """Get latest tick/reference ISO timestamp."""
        pass

    @abstractmethod
    async def subscribe_realtime(self, symbols: List[str]) -> None:
        """Subscribe to real-time tick updates for specified instruments."""
        pass

    @abstractmethod
    async def unsubscribe_realtime(self, symbols: List[str]) -> None:
        """Unsubscribe from real-time tick updates."""
        pass

    @abstractmethod
    def is_live_provider(self) -> bool:
        """Return True only if this provider is actively connected to live external feed."""
        pass

    @abstractmethod
    def provider_name(self) -> str:
        """Return human-readable identifier of the market data provider."""
        pass

    @abstractmethod
    def provider_status(self) -> str:
        """Return operational status: LIVE, DELAYED, UNCONFIGURED, OFFLINE."""
        pass
