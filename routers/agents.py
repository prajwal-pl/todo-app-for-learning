from fastapi import APIRouter, Depends
from fastapi.sse import EventSourceResponse
from utils.agent import run_agent, stream_agent_response
from db.models import User
from users import current_active_user
from collections.abc import AsyncIterable
from typing import Any

router = APIRouter()


@router.get("/assistant/chat")
async def chat(user: User = Depends(current_active_user)):
    response = await run_agent(user.id)
    return response


@router.get("/assistant/stream", response_class=EventSourceResponse)
async def stream(
    user: User = Depends(current_active_user),
) -> AsyncIterable[dict[str, Any]]:
    async for response in stream_agent_response(user.id):
        yield response
