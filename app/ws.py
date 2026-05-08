from time import time
from typing import Any, Dict

from fastapi import WebSocket, WebSocketDisconnect

from app.auth import get_user_by_token_for_ws
from app.game_state import game_state
from app.logger import log_event
from app.metrics import inc, observe_latency, set_connection


async def handle_game_ws(websocket: WebSocket, token: str) -> None:
    username = get_user_by_token_for_ws(token)
    if not username:
        await websocket.close(code=4401)
        return

    await websocket.accept()
    await game_state.connect(username, websocket)
    inc("ws_connections_total")
    set_connection(username, True)

    log_event("INFO", "ws_connected", "player connected", player=username)

    try:
        await websocket.send_json({
            "type": "welcome",
            "player": username,
            "server_ts": time(),
        })

        while True:
            raw: Dict[str, Any] = await websocket.receive_json()
            inc("messages_received_total")

            msg_type = raw.get("type")
            started = time()

            if msg_type == "join_room":
                room_id = raw.get("room_id")
                ok = await game_state.join_room(username, room_id)
                if not ok:
                    inc("errors_total")
                    await websocket.send_json({"type": "error", "message": "room not found"})
                    continue

                await websocket.send_json({"type": "joined_room", "room_id": room_id})
                await game_state.broadcast_room(room_id, {
                    "type": "player_joined",
                    "room_id": room_id,
                    "player": username,
                })
                log_event("INFO", "join_room", "player joined room", room_id=room_id, player=username)

            elif msg_type == "leave_room":
                room_id = await game_state.leave_room(username)
                if room_id:
                    await game_state.broadcast_room(room_id, {
                        "type": "player_left",
                        "room_id": room_id,
                        "player": username,
                    })
                    log_event("INFO", "leave_room", "player left room", room_id=room_id, player=username)

            elif msg_type == "move":
                x = float(raw.get("x", 0))
                y = float(raw.get("y", 0))
                room_id = await game_state.move(username, x, y)
                if not room_id:
                    inc("errors_total")
                    await websocket.send_json({"type": "error", "message": "not in room"})
                    continue

                await game_state.broadcast_room(room_id, {
                    "type": "player_moved",
                    "room_id": room_id,
                    "player": username,
                    "x": x,
                    "y": y,
                    "server_ts": time(),
                })
                inc("messages_sent_total")
                log_event("INFO", "move", "player moved", room_id=room_id, player=username)

            elif msg_type == "chat":
                state = await game_state.snapshot()
                player = state["players"].get(username, {})
                room_id = player.get("room_id")
                if not room_id:
                    await websocket.send_json({"type": "error", "message": "not in room"})
                    continue

                await game_state.broadcast_room(room_id, {
                    "type": "chat",
                    "room_id": room_id,
                    "player": username,
                    "message": str(raw.get("message", ""))[:200],
                    "server_ts": time(),
                })
                inc("messages_sent_total")
                log_event("INFO", "chat", "player chat message", room_id=room_id, player=username)

            elif msg_type == "ping":
                client_ts = float(raw.get("client_ts", time()))
                latency_ms = max(0.0, (time() - client_ts) * 1000.0)
                observe_latency(latency_ms)
                await websocket.send_json({
                    "type": "pong",
                    "client_ts": client_ts,
                    "server_ts": time(),
                    "latency_ms": round(latency_ms, 2),
                })

            else:
                inc("errors_total")
                await websocket.send_json({"type": "error", "message": f"unknown type: {msg_type}"})
                log_event("WARN", "unknown_message", "unknown websocket message", player=username, extra=raw)

            elapsed_ms = (time() - started) * 1000
            if elapsed_ms > 200:
                log_event(
                    "WARN",
                    "slow_message",
                    "message handling too slow",
                    player=username,
                    latency_ms=elapsed_ms,
                    extra={"type": msg_type},
                )

    except WebSocketDisconnect:
        pass
    except Exception as exc:
        inc("errors_total")
        log_event("ERROR", "ws_exception", str(exc), player=username)
    finally:
        room_id = await game_state.disconnect(username)
        inc("ws_disconnects_total")
        set_connection(username, False)

        if room_id:
            await game_state.broadcast_room(room_id, {
                "type": "player_disconnected",
                "room_id": room_id,
                "player": username,
            })

        log_event("INFO", "ws_disconnected", "player disconnected", room_id=room_id, player=username)
