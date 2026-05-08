from collections import deque
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
import json
import threading

MAX_LOGS = 5000
_logs = deque(maxlen=MAX_LOGS)
_lock = threading.Lock()


def log_event(
    level: str,
    event: str,
    message: str,
    room_id: Optional[str] = None,
    player: Optional[str] = None,
    latency_ms: Optional[float] = None,
    extra: Optional[Dict[str, Any]] = None,
) -> None:
    item = {
        "time": datetime.now(timezone.utc).isoformat(),
        "level": level.upper(),
        "event": event,
        "message": message,
        "room_id": room_id,
        "player": player,
        "latency_ms": latency_ms,
        "extra": extra or {},
    }
    with _lock:
        _logs.append(item)

    print(json.dumps(item, ensure_ascii=False))


def query_logs(
    level: Optional[str] = None,
    event: Optional[str] = None,
    room_id: Optional[str] = None,
    player: Optional[str] = None,
    limit: int = 100,
) -> List[Dict[str, Any]]:
    level = level.upper() if level else None

    with _lock:
        data = list(_logs)

    result = []
    for item in reversed(data):
        if level and item["level"] != level:
            continue
        if event and item["event"] != event:
            continue
        if room_id and item["room_id"] != room_id:
            continue
        if player and item["player"] != player:
            continue
        result.append(item)
        if len(result) >= limit:
            break

    return result
