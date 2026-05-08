from fastapi import APIRouter, Depends

from app.auth import get_current_user
from app.game_state import game_state
from app.metrics import inc
from app.logger import log_event
from app.schemas import CreateRoomResponse

router = APIRouter(prefix="/api/game", tags=["game"])


@router.post("/rooms", response_model=CreateRoomResponse)
async def create_room(username: str = Depends(get_current_user)):
    room_id = await game_state.create_room()
    inc("rooms_created_total")
    log_event("INFO", "create_room", "room created", room_id=room_id, player=username)
    return CreateRoomResponse(room_id=room_id)


@router.get("/state")
async def get_state(username: str = Depends(get_current_user)):
    return await game_state.snapshot()
