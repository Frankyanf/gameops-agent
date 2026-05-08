import argparse
import asyncio
import random
import time
from statistics import mean

import httpx
import websockets
import json


class Stats:
    def __init__(self):
        self.latencies = []
        self.errors = 0
        self.connected = 0
        self.disconnected = 0
        self.messages = 0

    def add_latency(self, ms: float):
        self.latencies.append(ms)

    def snapshot(self):
        values = sorted(self.latencies)
        p95 = values[int((len(values) - 1) * 0.95)] if values else 0
        p99 = values[int((len(values) - 1) * 0.99)] if values else 0
        return {
            "connected": self.connected,
            "disconnected": self.disconnected,
            "messages": self.messages,
            "errors": self.errors,
            "avg_latency_ms": round(mean(values), 2) if values else 0,
            "p95_latency_ms": round(p95, 2),
            "p99_latency_ms": round(p99, 2),
            "samples": len(values),
        }


async def register_or_login(client: httpx.AsyncClient, base_url: str, username: str, password: str):
    payload = {"username": username, "password": password}

    r = await client.post(f"{base_url}/api/auth/register", json=payload)
    if r.status_code == 400:
        r = await client.post(f"{base_url}/api/auth/login", json=payload)

    r.raise_for_status()
    return r.json()["token"]


async def create_room(client: httpx.AsyncClient, base_url: str, token: str):
    r = await client.post(
        f"{base_url}/api/game/rooms",
        headers={"Authorization": f"Bearer {token}"},
    )
    r.raise_for_status()
    return r.json()["room_id"]


async def virtual_player(
    idx: int,
    server_http: str,
    server_ws: str,
    room_id: str,
    duration: int,
    stats: Stats,
):
    username = f"bot_{idx}"
    password = "123456"

    try:
        async with httpx.AsyncClient(timeout=10) as client:
            token = await register_or_login(client, server_http, username, password)

        ws_url = f"{server_ws}/ws/game?token={token}"

        async with websockets.connect(ws_url, ping_interval=None) as ws:
            stats.connected += 1

            await ws.recv()

            await ws.send(json.dumps({"type": "join_room", "room_id": room_id}))
            stats.messages += 1

            end_time = time.time() + duration

            while time.time() < end_time:
                now = time.time()
                x = random.uniform(0, 100)
                y = random.uniform(0, 100)

                await ws.send(json.dumps({"type": "move", "x": x, "y": y}))
                stats.messages += 1

                await ws.send(json.dumps({"type": "ping", "client_ts": now}))
                stats.messages += 1

                for _ in range(2):
                    try:
                        msg = await asyncio.wait_for(ws.recv(), timeout=0.2)
                        data = json.loads(msg)
                        if data.get("type") == "pong":
                            stats.add_latency(data.get("latency_ms", 0))
                    except asyncio.TimeoutError:
                        break

                await asyncio.sleep(random.uniform(0.05, 0.2))

    except Exception as exc:
        stats.errors += 1
        print(f"[bot_{idx}] error: {exc}")
    finally:
        stats.disconnected += 1


async def reporter(stats: Stats, interval: int = 5):
    while True:
        await asyncio.sleep(interval)
        print("[stats]", json.dumps(stats.snapshot(), ensure_ascii=False))


async def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--users", type=int, default=100)
    parser.add_argument("--duration", type=int, default=30)
    parser.add_argument("--server", type=str, default="http://127.0.0.1:8000")
    parser.add_argument("--batch-size", type=int, default=50)
    args = parser.parse_args()

    server_http = args.server.rstrip("/")
    server_ws = server_http.replace("http://", "ws://").replace("https://", "wss://")

    async with httpx.AsyncClient(timeout=10) as client:
        admin_token = await register_or_login(client, server_http, "load_admin", "123456")
        room_id = await create_room(client, server_http, admin_token)

    print(f"room_id={room_id}")

    stats = Stats()
    reporter_task = asyncio.create_task(reporter(stats))

    tasks = []
    for i in range(args.users):
        task = asyncio.create_task(
            virtual_player(
                idx=i,
                server_http=server_http,
                server_ws=server_ws,
                room_id=room_id,
                duration=args.duration,
                stats=stats,
            )
        )
        tasks.append(task)

        if (i + 1) % args.batch_size == 0:
            await asyncio.sleep(1)

    await asyncio.gather(*tasks)
    reporter_task.cancel()

    print("final:", json.dumps(stats.snapshot(), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    asyncio.run(main())
