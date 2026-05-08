from typing import Optional
from fastapi import APIRouter, Query

from app.metrics import snapshot
from app.logger import query_logs
from app.game_state import game_state

router = APIRouter(prefix="/api/ops", tags=["ops"])


@router.get("/metrics")
def get_metrics():
    return snapshot()


@router.get("/logs")
def get_logs(
    level: Optional[str] = Query(default=None),
    event: Optional[str] = Query(default=None),
    room_id: Optional[str] = Query(default=None),
    player: Optional[str] = Query(default=None),
    limit: int = Query(default=100, ge=1, le=1000),
):
    return {
        "items": query_logs(
            level=level,
            event=event,
            room_id=room_id,
            player=player,
            limit=limit,
        )
    }


@router.get("/rooms")
async def get_rooms():
    state = await game_state.snapshot()
    return state["rooms"]
