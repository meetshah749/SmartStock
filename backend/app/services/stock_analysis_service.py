"""Predictions service: data access and application behavior."""

from typing import Any, Optional

from fastapi import HTTPException

from app.services.analysis_service import comparison_service, signal_model
from app.services.demo_news_service import news_service
from app.services.market_data_service import get_market_provider

provider = get_market_provider()


async def get_stock_ai_prediction(symbol: str) -> Any:
    """Get AI prediction signal, confidence meter, target prices, and explainable feature attributions for a given ticker."""
    stock = await provider.get_stock_quote(symbol)
    if not stock:
        raise HTTPException(status_code=404, detail=f"Stock ticker '{symbol}' not found")

    history = await provider.get_historical_prices(symbol, timeframe="3M")
    try:
        closes = [float(bar["close"]) for bar in history]
        prediction = signal_model.predict(
            symbol=symbol, current_price=float(stock["price"]), historical_closes=closes
        )
    except (ValueError, TypeError, KeyError) as exc:
        raise HTTPException(
            status_code=503, detail="Insufficient valid historical data for a technical signal"
        ) from exc
    prediction["data_status"] = stock.get("data_status", "UNKNOWN")

    return prediction


async def get_stock_news(symbol: str) -> Any:
    """Get news articles and sentiment ratings for a specific stock symbol."""
    return news_service.get_stock_news(symbol)


async def compare_two_stocks(symbol_a: str, symbol_b: str) -> Any:
    """Compare two stocks using AI-style technical scoring to determine the better buy candidate."""
    try:
        return await comparison_service.compare_stocks(symbol_a, symbol_b)
    except ValueError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


async def get_macro_market_news(category: Optional[str]) -> Any:
    """Get overall market news feed with sentiment badges."""
    return news_service.get_market_news(category=category)
