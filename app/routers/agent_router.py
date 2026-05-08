from fastapi import APIRouter

from app.agent import agent
from app.schemas import DiagnoseRequest

router = APIRouter(prefix="/api/agent", tags=["agent"])


@router.post("/diagnose")
async def diagnose(req: DiagnoseRequest):
    return await agent.diagnose(req.question)
