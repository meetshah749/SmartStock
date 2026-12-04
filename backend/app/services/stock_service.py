"""Stocks service: data access and application behavior."""

import asyncio
import json
from typing import Any, Optional

from fastapi import HTTPException, WebSocket, WebSocketDisconnect, status

from app.market.equity_universe import list_indian_equities
from app.market.symbols import normalize_symbol
from app.services.market_data_service import BaseMarketDataProvider, get_market_provider
from smartstock_ml.technical_indicators import compute_indicators_series


async def get_market_operational_status(provider: BaseMarketDataProvider) -> Any:
    """Return exchange operating status (OPEN, CLOSED, PRE-OPEN) and data provider health."""
    return await provider.get_market_status()


async def search_stocks(q: str, provider: BaseMarketDataProvider) -> Any:
    results = await provider.search_stocks(q)
    return results


async def get_market_indices(provider: BaseMarketDataProvider) -> Any:
    indices = await provider.get_market_indices()
    return indices


async def list_stock_universe(q: Optional[str], exchange: Optional[str], limit: int) -> Any:
    """Return the curated Indian equity directory without making hundreds of quote requests."""
    entries = list_indian_equities()
    if q:
        query = q.casefold().strip()
        entries = [
            item
            for item in entries
            if query in item["symbol"].casefold()
            or query in item["company_name"].casefold()
            or query in item["sector"].casefold()
            or query in item["industry"].casefold()
        ]
    if exchange:
        exchange_normalized = exchange.strip().upper()
        entries = [item for item in entries if exchange_normalized in item["listing_exchanges"]]
    return entries[:limit]


async def list_stocks(provider: BaseMarketDataProvider) -> Any:
    catalog = ["RELIANCE", "TCS", "INFY", "HDFCBANK", "ICICIBANK", "SBIN", "ITC", "TATAMOTORS"]
    results = []
    for s in catalog:
        quote = await provider.get_stock_quote(s)
        if quote:
            results.append(quote)
    return results


async def compare_stocks(symbol_a: str, symbol_b: str, provider: BaseMarketDataProvider) -> Any:
    """
    Return comparison data for two stock symbols.
    Includes basic company info and latest quotes for both symbols.
    """
    info_a = await provider.get_company_info(symbol_a)
    quote_a = await provider.get_stock_quote(symbol_a)
    info_b = await provider.get_company_info(symbol_b)
    quote_b = await provider.get_stock_quote(symbol_b)
    if not (info_a and quote_a):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Stock with symbol '{symbol_a}' not found",
        )
    if not (info_b and quote_b):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Stock with symbol '{symbol_b}' not found",
        )
    return {
        "symbol_a": normalize_symbol(symbol_a),
        "symbol_b": normalize_symbol(symbol_b),
        "info_a": info_a,
        "quote_a": quote_a,
        "info_b": info_b,
        "quote_b": quote_b,
    }


async def get_stock_details(symbol: str, provider: BaseMarketDataProvider) -> Any:
    info = await provider.get_company_info(symbol)
    quote = await provider.get_stock_quote(symbol)
    if not info or not quote:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Stock with symbol '{symbol}' not found",
        )
    return {**info, "quote": quote}


async def get_stock_quote(symbol: str, provider: BaseMarketDataProvider) -> Any:
    quote = await provider.get_stock_quote(symbol)
    if not quote:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Stock with symbol '{symbol}' not found",
        )
    return quote


async def get_stock_historical_prices(
    symbol: str, timeframe: str, provider: BaseMarketDataProvider
) -> Any:
    history = await provider.get_historical_prices(symbol, timeframe=timeframe)
    if not history:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Historical price data for '{symbol}' not available",
        )
    return history


async def get_stock_indicators(
    symbol: str, timeframe: str, provider: BaseMarketDataProvider
) -> Any:
    history = await provider.get_historical_prices(symbol, timeframe=timeframe)
    if not history:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Historical data for '{symbol}' not available",
        )
    intraday = all(
        row.get("bar_interval") in {"1m", "5m", "15m", "30m", "60m", "1h"} for row in history
    )
    try:
        indicators = compute_indicators_series(history, intraday=intraday)
    except (ValueError, KeyError, TypeError):
        raise HTTPException(
            status_code=503, detail="Valid historical bars are unavailable for indicators"
        ) from None
    return {
        "symbol": normalize_symbol(symbol),
        "timeframe": timeframe,
        "indicators": indicators,
        "timestamps": [row["timestamp"] for row in history],
        "source": history[-1].get("source"),
        "data_status": history[-1].get("data_status", "HISTORICAL"),
        "adjustment_status": history[-1].get("adjustment_status", "UNVERIFIED"),
    }


async def market_data_websocket(websocket: WebSocket):
    """
    Real-time market data WebSocket gateway.
    Streams normalized ticks from external provider to connected frontend clients,
    or broadcasts provider status and heartbeats when live stream is unavailable.
    """
    await websocket.accept()
    provider = get_market_provider()
    from app.integrations.market_data.upstox_provider import UpstoxProvider

    if isinstance(provider, UpstoxProvider):
        await websocket.send_json(
            {
                "type": "status",
                "data_status": "UNAVAILABLE",
                "message": "Use the authenticated personal /api/v1/market/stream endpoint.",
            }
        )
        await websocket.close(code=1008)
        return
    subscribed_symbols: set = set()

    # Initial connection status notification
    init_status = {
        "type": "status",
        "connection": "connected",
        "provider_name": provider.provider_name(),
        "provider_status": provider.provider_status(),
        "is_live": provider.is_live_provider(),
        "data_status": "LIVE" if provider.is_live_provider() else "DEVELOPMENT DATA",
        "message": (
            "Connected to live market data feed."
            if provider.is_live_provider()
            else "TrueData credentials not configured. Live streaming paused; displaying benchmark reference data."
        ),
    }
    await websocket.send_text(json.dumps(init_status))

    async def heartbeat_sender():
        try:
            while True:
                await asyncio.sleep(15)
                # Send periodic heartbeat / status
                m_status = await provider.get_market_status()
                hb = {
                    "type": "heartbeat",
                    "market_status": m_status["market_status"],
                    "time_formatted": m_status["time_formatted"],
                    "data_status": m_status["data_status"],
                    "provider_status": provider.provider_status(),
                }
                await websocket.send_text(json.dumps(hb))
        except (asyncio.CancelledError, WebSocketDisconnect):
            pass
        except Exception:
            pass

    hb_task = asyncio.create_task(heartbeat_sender())

    try:
        while True:
            text = await websocket.receive_text()
            try:
                msg = json.loads(text)
                msg_type = msg.get("type")
                if msg_type == "subscribe":
                    symbols = [normalize_symbol(s) for s in msg.get("symbols", [])]
                    subscribed_symbols.update(symbols)
                    await provider.subscribe_realtime(symbols)
                    # Respond with latest quote for each subscribed symbol
                    for s in symbols:
                        q = await provider.get_stock_quote(s)
                        if q:
                            await websocket.send_text(json.dumps({"type": "quote", "data": q}))
                elif msg_type == "unsubscribe":
                    symbols = [normalize_symbol(s) for s in msg.get("symbols", [])]
                    for s in symbols:
                        subscribed_symbols.discard(s)
                    await provider.unsubscribe_realtime(symbols)
                elif msg_type == "ping":
                    await websocket.send_text(json.dumps({"type": "pong"}))
            except json.JSONDecodeError:
                pass
    except WebSocketDisconnect:
        pass
    finally:
        hb_task.cancel()
        if subscribed_symbols:
            await provider.unsubscribe_realtime(list(subscribed_symbols))
