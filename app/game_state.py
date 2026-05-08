from dataclasses import dataclass, field
from typing import Dict, Set, Any, Optional
from uuid import uuid4
import asyncio
from fastapi import WebSocket


@dataclass
class PlayerState:
    username: str
    x: float = 0.0
    y: float = 0.0
    hp: int = 100
    room_id: Optional[str] = None


@dataclass
class Room:
    room_id: str
    players: Set[str] = field(default_factory=set)


class GameState:
    def __init__(self) -> None:
        self.rooms: Dict[str, Room] = {}
        self.players: Dict[str, PlayerState] = {}
        self.sockets: Dict[str, WebSocket] = {}
        self.lock = asyncio.Lock()

    async def connect(self, username: str, websocket: WebSocket) -> None:
        async with self.lock:
            self.sockets[username] = websocket
            self.players.setdefault(username, PlayerState(username=username))

    async def disconnect(self, username: str) -> Optional[str]:
        async with self.lock:
            self.sockets.pop(username, None)
            player = self.players.get(username)
            room_id = player.room_id if player else None
            if room_id and room_id in self.rooms:
                self.rooms[room_id].players.discard(username)
            if player:
                player.room_id = None
            return room_id

    async def create_room(self) -> str:
        async with self.lock:
            room_id = f"room_{uuid4().hex[:8]}"
            self.rooms[room_id] = Room(room_id=room_id)
            return room_id

    async def join_room(self, username: str, room_id: str) -> bool:
        async with self.lock:
            if room_id not in self.rooms:
                return False

            player = self.players.setdefault(username, PlayerState(username=username))
            if player.room_id and player.room_id in self.rooms:
                self.rooms[player.room_id].players.discard(username)

            player.room_id = room_id
            self.rooms[room_id].players.add(username)
            return True

    async def leave_room(self, username: str) -> Optional[str]:
        async with self.lock:
            player = self.players.get(username)
            if not player or not player.room_id:
                return None
            room_id = player.room_id
            if room_id in self.rooms:
                self.rooms[room_id].players.discard(username)
            player.room_id = None
            return room_id

    async def move(self, username: str, x: float, y: float) -> Optional[str]:
        async with self.lock:
            player = self.players.get(username)
            if not player or not player.room_id:
                return None
            player.x = x
            player.y = y
            return player.room_id

    async def broadcast_room(self, room_id: str, payload: Dict[str, Any]) -> None:
        async with self.lock:
            room = self.rooms.get(room_id)
            if not room:
                return
            targets = [
                self.sockets[u]
                for u in room.players
                if u in self.sockets
            ]

        for ws in targets:
            try:
                await ws.send_json(payload)
            except Exception:
                pass

    async def snapshot(self) -> Dict[str, Any]:
        async with self.lock:
            return {
                "rooms": {
                    rid: {
                        "room_id": rid,
                        "players": list(room.players),
                        "player_count": len(room.players),
                    }
                    for rid, room in self.rooms.items()
                },
                "players": {
                    username: {
                        "username": p.username,
                        "x": p.x,
                        "y": p.y,
                        "hp": p.hp,
                        "room_id": p.room_id,
                        "online": username in self.sockets,
                    }
                    for username, p in self.players.items()
                },
            }


game_state = GameState()
