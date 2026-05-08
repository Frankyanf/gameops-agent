from typing import Any, Dict, List
import json

import httpx

from app.config import settings
from app.game_state import game_state
from app.logger import query_logs
from app.metrics import snapshot


class GameOpsAgent:
    """
    Lightweight diagnosis agent for game server operations.

    When OPENAI_API_KEY is not configured, the agent falls back to
    a rule-based diagnosis so the project remains runnable locally.
    """

    async def get_context(self) -> Dict[str, Any]:
        logs = query_logs(limit=80)
        error_logs = query_logs(level="ERROR", limit=30)
        warn_logs = query_logs(level="WARN", limit=30)
        metrics = snapshot()
        state = await game_state.snapshot()

        return {
            "metrics": metrics,
            "recent_logs": logs,
            "error_logs": error_logs,
            "warn_logs": warn_logs,
            "rooms": state["rooms"],
            "players": state["players"],
        }

    def rule_based_diagnosis(self, question: str, ctx: Dict[str, Any]) -> str:
        metrics = ctx["metrics"]
        error_logs = ctx["error_logs"]
        warn_logs = ctx["warn_logs"]
        rooms = ctx["rooms"]

        lines: List[str] = []
        lines.append("## GameOps-Agent Diagnosis Report")
        lines.append("")
        lines.append(f"Question: {question}")
        lines.append("")
        lines.append("### 1. Current Metrics")
        lines.append(f"- Online players: {metrics.get('online_players')}")
        lines.append(f"- Total connections: {metrics.get('total_connections')}")
        lines.append(f"- Disconnects: {metrics.get('disconnects')}")
        lines.append(f"- Messages received: {metrics.get('messages_received')}")
        lines.append(f"- Messages sent: {metrics.get('messages_sent')}")
        lines.append(f"- Errors: {metrics.get('errors')}")
        lines.append(f"- Average latency: {metrics.get('avg_latency_ms')} ms")
        lines.append(f"- P95 latency: {metrics.get('p95_latency_ms')} ms")
        lines.append(f"- P99 latency: {metrics.get('p99_latency_ms')} ms")
        lines.append("")

        lines.append("### 2. Diagnosis")
        p95 = metrics.get("p95_latency_ms", 0)
        errors = metrics.get("errors", 0)
        disconnects = metrics.get("disconnects", 0)
        total_connections = max(metrics.get("total_connections", 0), 1)

        if p95 > 300:
            lines.append(
                f"- P95 latency is {p95} ms, which is elevated. The likely causes are heavy room broadcasts, crowded rooms, or slow message handling."
            )
        else:
            lines.append("- P95 latency is currently within a reasonable range.")

        if errors > 0:
            lines.append(
                f"- Error count is {errors}. Recent WARN and ERROR logs should be reviewed first."
            )
        else:
            lines.append("- No obvious error spike is visible from the current counters.")

        if disconnects / total_connections > 0.3 and total_connections > 20:
            lines.append(
                "- The disconnect ratio is relatively high. Possible causes include unstable clients, slow server handling, or heartbeat settings that are too aggressive."
            )
        else:
            lines.append("- The disconnect ratio does not currently look abnormal.")

        if rooms:
            heavy_rooms = sorted(rooms.values(), key=lambda room: room["player_count"], reverse=True)[:3]
            lines.append("")
            lines.append("### 3. Top Loaded Rooms")
            for room in heavy_rooms:
                lines.append(f"- {room['room_id']}: {room['player_count']} players")
        else:
            lines.append("")
            lines.append("### 3. Room Load")
            lines.append("- No active rooms were found.")

        lines.append("")
        lines.append("### 4. Recent WARN / ERROR Events")
        recent_abnormal = (error_logs + warn_logs)[:8]
        if not recent_abnormal:
            lines.append("- No WARN or ERROR logs were found in the recent sample.")
        else:
            for item in recent_abnormal:
                lines.append(
                    f"- [{item['level']}] {item['event']} room={item.get('room_id')} player={item.get('player')} msg={item['message']}"
                )

        lines.append("")
        lines.append("### 5. Suggested Actions")
        lines.append("- Throttle high-frequency movement messages during load tests.")
        lines.append("- Limit broadcasts to the relevant room and avoid unnecessary fan-out.")
        lines.append("- Prioritize P95 and P99 latency instead of relying only on average latency.")
        lines.append("- Move hot room state to Redis if you want to scale beyond a single process.")
        lines.append("- Add request_id, room_id, and player identifiers to logs for faster debugging.")
        return "\n".join(lines)

    async def llm_diagnosis(self, question: str, ctx: Dict[str, Any]) -> str:
        if not settings.openai_api_key:
            return self.rule_based_diagnosis(question, ctx)

        prompt = f"""
You are an SRE-style operations assistant for a multiplayer game backend.
Answer the user's question using the metrics, logs, and room state below.

Requirements:
1. Start with a concise conclusion.
2. Then list the evidence.
3. End with specific optimization suggestions.
4. Keep the explanation practical and easy to understand for a student project.

User question:
{question}

Context JSON:
{json.dumps(ctx, ensure_ascii=False)[:12000]}
"""

        headers = {
            "Authorization": f"Bearer {settings.openai_api_key}",
            "Content-Type": "application/json",
        }

        payload = {
            "model": settings.openai_model,
            "messages": [
                {
                    "role": "system",
                    "content": "You are a senior SRE assistant for a multiplayer game server.",
                },
                {"role": "user", "content": prompt},
            ],
            "temperature": 0.2,
        }

        async with httpx.AsyncClient(timeout=30) as client:
            resp = await client.post(
                "https://api.openai.com/v1/chat/completions",
                headers=headers,
                json=payload,
            )
            resp.raise_for_status()
            data = resp.json()
            return data["choices"][0]["message"]["content"]

    async def diagnose(self, question: str) -> Dict[str, Any]:
        ctx = await self.get_context()
        answer = await self.llm_diagnosis(question, ctx)
        return {
            "answer": answer,
            "context_summary": {
                "metrics": ctx["metrics"],
                "error_log_count": len(ctx["error_logs"]),
                "warn_log_count": len(ctx["warn_logs"]),
                "room_count": len(ctx["rooms"]),
                "player_count": len(ctx["players"]),
            },
        }


agent = GameOpsAgent()
