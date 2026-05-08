from fastapi import FastAPI, WebSocket
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.database import Base, engine
from app.routers.auth_router import router as auth_router
from app.routers.game_router import router as game_router
from app.routers.ops_router import router as ops_router
from app.routers.agent_router import router as agent_router
from app.ws import handle_game_ws

Base.metadata.create_all(bind=engine)

app = FastAPI(title=settings.app_name)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router)
app.include_router(game_router)
app.include_router(ops_router)
app.include_router(agent_router)


@app.get("/")
def root():
    return {
        "name": settings.app_name,
        "docs": "/docs",
        "health": "/health",
    }


@app.get("/health")
def health():
    return {"status": "ok"}


@app.websocket("/ws/game")
async def game_ws(websocket: WebSocket, token: str):
    await handle_game_ws(websocket, token)
