from typing import Any, Optional

from fastapi import APIRouter, Query

from app.services import stock_analysis_service

router = APIRouter(prefix="", tags=["AI Predictions & Market News"])


@router.get("/stocks/{symbol}/prediction")
async def get_stock_ai_prediction(symbol: str) -> Any:
    return await stock_analysis_service.get_stock_ai_prediction(symbol=symbol)


@router.get("/stocks/{symbol}/news")
async def get_stock_news(symbol: str, demo: bool = False) -> Any:
    return await stock_analysis_service.get_stock_news(symbol=symbol) if demo else []


@router.get("/stocks/compare")
async def compare_two_stocks(
    symbol_a: str = Query(..., alias="symbol_a", description="First stock ticker to compare"),
    symbol_b: str = Query(..., alias="symbol_b", description="Second stock ticker to compare"),
) -> Any:
    return await stock_analysis_service.compare_two_stocks(symbol_a=symbol_a, symbol_b=symbol_b)


@router.get("/news")
async def get_macro_market_news(category: Optional[str] = Query(None), demo: bool = False) -> Any:
    return await stock_analysis_service.get_macro_market_news(category=category) if demo else []
