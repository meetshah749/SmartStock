from typing import Any, List, Optional

from fastapi import APIRouter, Depends, Query, WebSocket

from app.services import stock_service
from app.services.market_data_service import BaseMarketDataProvider, get_market_provider

router = APIRouter(prefix="/stocks", tags=["Market Data & Stocks"])


@router.get("/{symbol}/assessment", response_model=dict)
async def stock_assessment(
    symbol: str, provider: BaseMarketDataProvider = Depends(get_market_provider)
):
    from app.services.assessment_service import assessment

    return await assessment(provider, symbol)


@router.get("/status", response_model=dict)
async def get_market_operational_status(
    provider: BaseMarketDataProvider = Depends(get_market_provider),
) -> Any:
    return await stock_service.get_market_operational_status(provider=provider)


@router.get("/search", response_model=List[dict])
async def search_stocks(
    q: str = Query(..., min_length=1, description="Search query by symbol or company name"),
    provider: BaseMarketDataProvider = Depends(get_market_provider),
) -> Any:
    return await stock_service.search_stocks(q=q, provider=provider)


@router.get("/indices", response_model=List[dict])
async def get_market_indices(
    provider: BaseMarketDataProvider = Depends(get_market_provider),
) -> Any:
    return await stock_service.get_market_indices(provider=provider)


@router.get("/universe", response_model=List[dict])
async def list_stock_universe(
    q: Optional[str] = Query(
        None, min_length=1, description="Filter by symbol, company, or sector"
    ),
    exchange: Optional[str] = Query(None, description="Filter for NSE or BSE listings"),
    limit: int = Query(250, ge=1, le=500),
) -> Any:
    return await stock_service.list_stock_universe(q=q, exchange=exchange, limit=limit)


@router.get("", response_model=List[dict])
async def list_stocks(
    provider: BaseMarketDataProvider = Depends(get_market_provider),
) -> Any:
    # Standard catalog of top Indian Equities
    return await stock_service.list_stocks(provider=provider)


@router.get("/compare/basic", response_model=dict)
async def compare_stocks(
    symbol_a: str = Query(..., description="First stock symbol"),
    symbol_b: str = Query(..., description="Second stock symbol"),
    provider: BaseMarketDataProvider = Depends(get_market_provider),
) -> Any:
    return await stock_service.compare_stocks(
        symbol_a=symbol_a, symbol_b=symbol_b, provider=provider
    )


@router.get("/{symbol}", response_model=dict)
async def get_stock_details(
    symbol: str,
    provider: BaseMarketDataProvider = Depends(get_market_provider),
) -> Any:
    return await stock_service.get_stock_details(symbol=symbol, provider=provider)


@router.get("/{symbol}/quote", response_model=dict)
async def get_stock_quote(
    symbol: str,
    provider: BaseMarketDataProvider = Depends(get_market_provider),
) -> Any:
    return await stock_service.get_stock_quote(symbol=symbol, provider=provider)


@router.get("/{symbol}/prices", response_model=List[dict])
async def get_stock_historical_prices(
    symbol: str,
    timeframe: str = Query("1D", description="Timeframe: 1D, 1W, 1M, 3M, 6M, 1Y, 5Y"),
    provider: BaseMarketDataProvider = Depends(get_market_provider),
) -> Any:
    return await stock_service.get_stock_historical_prices(
        symbol=symbol, timeframe=timeframe, provider=provider
    )


@router.get("/{symbol}/indicators", response_model=dict)
async def get_stock_indicators(
    symbol: str,
    timeframe: str = Query("1D", description="Timeframe for indicator computation"),
    provider: BaseMarketDataProvider = Depends(get_market_provider),
) -> Any:
    return await stock_service.get_stock_indicators(
        symbol=symbol, timeframe=timeframe, provider=provider
    )


@router.websocket("/ws")
async def market_data_websocket(websocket: WebSocket):
    return await stock_service.market_data_websocket(websocket=websocket)
