import asyncio
import json
import time

from fastapi import (
    APIRouter,
    Depends,
    Header,
    HTTPException,
    Query,
    Request,
    WebSocket,
    WebSocketDisconnect,
)
from fastapi.responses import StreamingResponse

from app.core.config import settings
from app.core.security import get_current_user
from app.database.session import AsyncSessionLocal, get_async_db
from app.integrations.market_data.upstox_provider import UpstoxProvider
from app.market.equity_universe import INDIAN_EQUITY_UNIVERSE
from app.schemas.market import MarketOverview
from app.services.discovery_service import overview
from app.services.market_data_service import get_market_provider
from app.services.market_sync_service import catalog, get_market_hub

router = APIRouter(prefix="/market", tags=["Market discovery"])


@router.get("/research-shortlist")
async def research_shortlist(provider=Depends(get_market_provider)):
    from app.services.assessment_service import shortlist

    return await shortlist(provider)


@router.get("/catalog")
async def market_catalog(
    q: str = Query("", max_length=100),
    exchange: str = Query("ALL", pattern="^(ALL|NSE|BSE)$"),
    sort: str = Query("symbol", pattern="^(symbol|company_name|sector)$"),
    cursor: str | None = Query(None, max_length=150),
    limit: int = Query(10, ge=1, le=50),
):
    return catalog(q, exchange, sort, cursor, limit)


async def sync_access(authorization: str = Header(""), db=Depends(get_async_db, scope="function")):
    provider = get_market_provider()
    if isinstance(provider, UpstoxProvider):
        provider.ensure_access()
        token = authorization.removeprefix("Bearer ")
        user = await get_current_user(db=db, token=token)
        if (
            not user.is_active
            or not settings.UPSTOX_PERSONAL_USER_ID
            or user.id != settings.UPSTOX_PERSONAL_USER_ID
        ):
            raise HTTPException(403, "This personal feed is restricted to its configured owner.")
    return get_market_hub(provider)


def sync_symbols(value):
    symbols = list(dict.fromkeys(value.split(","))) if value else []
    if len(symbols) > 100 or any(s not in INDIAN_EQUITY_UNIVERSE for s in symbols):
        raise HTTPException(422, "Subscribe to at most 100 curated directory symbols.")
    return symbols


@router.get("/snapshots")
async def local_quote_snapshots(request: Request, symbols: str = Query("", max_length=500)):
    """Bounded quote preview for a localhost private development instance.

    Streaming remains owner authenticated. Public/production instances cannot
    expose the configured personal provider through this preview endpoint.
    """
    if (
        settings.ENVIRONMENT != "development"
        or settings.MARKET_DATA_USAGE != "private"
        or not request.client
        or request.client.host not in {"127.0.0.1", "::1"}
    ):
        raise HTTPException(
            403, "Quote previews are only available in private localhost development."
        )
    selected = sync_symbols(symbols)
    if not 1 <= len(selected) <= 20:
        raise HTTPException(422, "Preview one to twenty visible companies.")
    provider = get_market_provider()
    if isinstance(provider, UpstoxProvider):
        provider.ensure_access()
    hub = get_market_hub(provider)
    await hub.refresh(selected)
    return hub.changes(selected, "", 0)


@router.get("/changes")
async def market_changes(
    symbols: str = Query("", max_length=2000),
    version: str = Query("", max_length=100),
    since: int = Query(0, ge=0),
    hub=Depends(sync_access),
):
    selected = sync_symbols(symbols)
    await hub.refresh(selected)
    await hub.market_status()
    return hub.changes(selected, version, since)


@router.get("/events")
async def market_events(
    request: Request,
    symbols: str = Query("", max_length=2000),
    version: str = Query("", max_length=100),
    since: int = Query(0, ge=0),
    hub=Depends(sync_access),
):
    selected = sync_symbols(symbols)

    async def events():
        current_version, sequence = version, since
        subscribed = False
        started = time.monotonic()
        try:
            try:
                await hub.subscribe(selected)
                subscribed = True
            except Exception:
                # Snapshots remain usable when a provider subscription is unavailable.
                pass
            await hub.refresh(selected)
            heartbeat = 0.0
            while time.monotonic() - started < 60 and not await request.is_disconnected():
                now = time.monotonic()
                due = now - heartbeat >= settings.MARKET_HEARTBEAT_SECONDS
                if due:
                    await hub.market_status()
                    # Non-streaming adapters and a stalled stream use shared snapshots.
                    if not hub.provider.is_live_provider():
                        await hub.refresh(selected)
                if due or sequence != hub.sequence:
                    payload = hub.changes(selected, current_version, sequence)
                    yield "data: " + json.dumps(payload) + "\n\n"
                    current_version, sequence = payload["version"], payload["sequence"]
                    heartbeat = now if due else heartbeat
                await asyncio.sleep(0.25)
        finally:
            if subscribed:
                await hub.unsubscribe(selected)

    return StreamingResponse(
        events(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-store",
            "X-Accel-Buffering": "no",
        },
    )


@router.get("/overview", response_model=MarketOverview)
async def market_overview():
    return await overview(get_market_provider())


@router.get("/provider")
async def provider_status():
    provider = get_market_provider()
    return {
        "provider": provider.provider_name(),
        "status": provider.provider_status(),
        "usage": settings.MARKET_DATA_USAGE,
        "capabilities": provider.capabilities(),
        "public_distribution_approved": False,
        "unavailable_reason": provider.disabled_reason()
        if isinstance(provider, UpstoxProvider)
        else None,
    }


@router.websocket("/stream")
async def personal_market_stream(websocket: WebSocket):
    # Browser never receives a broker token or signed upstream socket URL.
    # Authentication travels as the first message, not a logged URL parameter.
    await websocket.accept()
    provider = get_market_provider()
    owned = set()
    queue = asyncio.Queue(maxsize=20)
    sender = None
    try:
        message = await asyncio.wait_for(websocket.receive_json(), timeout=10)
        if not isinstance(provider, UpstoxProvider) or not settings.UPSTOX_PERSONAL_USER_ID:
            raise HTTPException(
                status_code=403, detail="Personal streaming owner is not configured."
            )
        async with AsyncSessionLocal() as db:
            user = await get_current_user(db=db, token=message.get("token", ""))
        if not user.is_active or user.id != settings.UPSTOX_PERSONAL_USER_ID:
            raise HTTPException(
                status_code=403, detail="This personal feed is restricted to its configured owner."
            )
        provider.ensure_access()
        from app.integrations.market_data.upstox_stream import UpstoxStream

        if provider.stream is None:
            provider.stream = UpstoxStream(provider)
        provider.stream.listeners.add(queue)

        async def send():
            while True:
                try:
                    event = await asyncio.wait_for(queue.get(), timeout=15)
                    if event.get("type") == "quote" and event["data"]["instrument_id"] not in owned:
                        continue
                    await websocket.send_json(event)
                except asyncio.TimeoutError:
                    await websocket.send_json(
                        {
                            "type": "heartbeat",
                            "provider_status": provider.provider_status(),
                            "data_status": "LIVE"
                            if provider.is_live_provider()
                            else "STALE_OR_WAITING",
                        }
                    )

        sender = asyncio.create_task(send())
        await websocket.send_json(
            {
                "type": "status",
                "data_status": "WAITING_FOR_SUBSCRIPTIONS",
                "source": "Upstox",
                "usage": "PRIVATE_PERSONAL_ONLY",
            }
        )
        while True:
            message = await websocket.receive_json()
            keys = message.get("instrument_keys", [])
            if (
                not isinstance(keys, list)
                or len(keys) > 100
                or not all(isinstance(key, str) and len(key) <= 100 for key in keys)
            ):
                await websocket.send_json(
                    {"type": "error", "detail": "Provide at most 100 instrument keys per message."}
                )
                continue
            if message.get("type") == "subscribe":
                verified = {
                    item["instrument_key"]
                    for key in keys
                    if (item := await provider.instrument(key))
                }
                additional = verified - owned
                if len(owned | additional) > 100:
                    await websocket.send_json(
                        {"type": "error", "detail": "Personal browser subscription limit reached."}
                    )
                    continue
                await provider.subscribe_realtime(list(additional))
                owned.update(additional)
            elif message.get("type") == "unsubscribe":
                removed = set(keys) & owned
                owned.difference_update(removed)
                await provider.unsubscribe_realtime(list(removed))
    except WebSocketDisconnect:
        pass
    except Exception:
        await websocket.close(
            code=1008, reason="Personal market stream unavailable or unauthorized."
        )
    finally:
        if sender:
            sender.cancel()
            await asyncio.gather(sender, return_exceptions=True)
        if isinstance(provider, UpstoxProvider) and provider.stream:
            provider.stream.listeners.discard(queue)
            if owned:
                await provider.unsubscribe_realtime(list(owned))
