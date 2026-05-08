from collections import defaultdict, deque
from statistics import mean
from threading import Lock
from time import time
from typing import Dict, Any, List

_lock = Lock()

_counters = defaultdict(int)
_latencies = deque(maxlen=10000)
_connections = {}
_start_ts = time()


def inc(name: str, value: int = 1) -> None:
    with _lock:
        _counters[name] += value


def set_connection(username: str, connected: bool) -> None:
    with _lock:
        if connected:
            _connections[username] = time()
        else:
            _connections.pop(username, None)


def observe_latency(ms: float) -> None:
    with _lock:
        _latencies.append(float(ms))


def _percentile(values: List[float], p: float) -> float:
    if not values:
        return 0.0
    values = sorted(values)
    idx = int((len(values) - 1) * p)
    return round(values[idx], 2)


def snapshot() -> Dict[str, Any]:
    with _lock:
        latencies = list(_latencies)
        counters = dict(_counters)
        online = len(_connections)

    uptime = round(time() - _start_ts, 2)

    return {
        "uptime_sec": uptime,
        "online_players": online,
        "total_connections": counters.get("ws_connections_total", 0),
        "disconnects": counters.get("ws_disconnects_total", 0),
        "messages_received": counters.get("messages_received_total", 0),
        "messages_sent": counters.get("messages_sent_total", 0),
        "errors": counters.get("errors_total", 0),
        "rooms_created": counters.get("rooms_created_total", 0),
        "avg_latency_ms": round(mean(latencies), 2) if latencies else 0,
        "p95_latency_ms": _percentile(latencies, 0.95),
        "p99_latency_ms": _percentile(latencies, 0.99),
        "latency_samples": len(latencies),
        "counters": counters,
    }
