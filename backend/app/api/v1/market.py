import asyncio

from fastapi import APIRouter, HTTPException, WebSocket, WebSocketDisconnect

from app.core.config import settings
from app.core.security import get_current_user
from app.database.session import AsyncSessionLocal
from app.integrations.market_data.upstox_provider import UpstoxProvider
from app.schemas.market import MarketOverview
from app.services.discovery_service import overview
from app.services.market_data_service import get_market_provider

router = APIRouter(prefix="/market", tags=["Market discovery"])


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
