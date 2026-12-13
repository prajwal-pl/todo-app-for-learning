from fastapi import APIRouter, Depends
from agent import run_agent
from models import User
from users import current_active_user

router = APIRouter()


@router.get("/assistant/chat")
async def chat(user: User = Depends(current_active_user)):
    response = await run_agent(user.id)
    return response
