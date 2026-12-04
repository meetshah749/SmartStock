"""Assistant HTTP entrypoint. Research and LLM orchestration live in services."""

from fastapi import APIRouter, Depends

from app.core.auth_throttle import throttle
from app.schemas.assistant import AssistantChatRequest
from app.services.assistant_service import answer_message

router = APIRouter(prefix="/assistant", tags=["AI Stock Assistant"])


@router.post("/chat", dependencies=[Depends(throttle("assistant", 20, 60))])
async def chat_with_assistant(payload: AssistantChatRequest) -> dict:
    return await answer_message(payload)
