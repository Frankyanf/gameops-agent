# GameOps-Agent

AI-assisted operations diagnosis MVP for multiplayer game backend scenarios.

This project combines several interview-friendly topics in one repository:
real-time multiplayer backend communication, load testing and observability,
and an AI diagnosis workflow built on top of runtime data.

Recommended target roles:

- Game backend engineering intern
- Multiplayer server engineering intern
- DevOps / platform / developer productivity intern
- AI agent / RAG application engineering intern
- Test development / performance testing intern

## Project Status

This repository is an MVP that is suitable for demos and continued iteration.
It already includes:

- A runnable HTTP + WebSocket service
- A basic user system with JWT authentication
- Room state management and message broadcasting
- Metrics, logs, load testing, and AI diagnosis flow

The goal is not to be a production-ready game backend. The goal is to show
backend design, observability thinking, and AI integration in one coherent project.

## Overview

GameOps-Agent uses `FastAPI + WebSocket` to implement a lightweight multiplayer
room service and the engineering pieces commonly expected around it:

- User registration, login, and JWT authentication
- Room creation, join, leave, movement sync, and chat broadcast
- Heartbeat latency observation, disconnect cleanup, and online state tracking
- Structured logs, runtime metrics, and room state inspection
- Load-test scripts for concurrent virtual players
- An AI diagnosis agent that summarizes logs, metrics, and room state

This is intentionally a service-side MVP that is easy to demo, load test,
observe, and explain in interviews.

## Highlights

- Real-time multiplayer flow implemented with WebSocket
- Basic observability through metrics and structured logging
- Load-test script for concurrent bot simulation
- AI diagnosis path with a rule-based fallback when no API key is provided
- Clear repo structure that works well as a portfolio project

## Why It Works As a Resume Project

- It is more than CRUD and includes real-time communication and room state
- It shows engineering awareness beyond API endpoints through logs and metrics
- The AI feature is grounded in concrete runtime inputs instead of being bolted on
- The scope is realistic for an individual project while still leaving room for extension

## Tech Stack

- Python 3.11+
- FastAPI
- WebSocket
- SQLAlchemy
- SQLite
- httpx
- PyJWT
- passlib
- pytest

## Features

### 1. Auth

- `POST /api/auth/register`
- `POST /api/auth/login`
- Shared token validation logic for HTTP and WebSocket flows

### 2. Game Rooms

- `POST /api/game/rooms`
- `GET /api/game/state`
- `WS /ws/game?token=...`

Supported WebSocket message types:

- `join_room`
- `leave_room`
- `move`
- `chat`
- `ping`

### 3. Operations and Observability

- `GET /api/ops/metrics`
- `GET /api/ops/logs`
- `GET /api/ops/rooms`

### 4. AI Diagnosis

- `POST /api/agent/diagnose`
- Summarizes logs, metrics, and room state
- Falls back to local rule-based diagnosis when `OPENAI_API_KEY` is not set

## Repository Layout

```text
gameops-agent/
├── app/
│   ├── main.py
│   ├── config.py
│   ├── database.py
│   ├── models.py
│   ├── schemas.py
│   ├── auth.py
│   ├── game_state.py
│   ├── metrics.py
│   ├── logger.py
│   ├── ws.py
│   ├── agent.py
│   └── routers/
├── scripts/
│   └── load_test.py
├── tests/
│   └── test_smoke.py
├── client.html
├── requirements.txt
├── Dockerfile
├── docker-compose.yml
├── .env.example
├── .gitignore
└── PROJECT_PUBLISH_CHECKLIST.md
```

## Quick Start

### Local

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

Windows PowerShell:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

Open:

```text
http://127.0.0.1:8000/docs
```

### Docker Compose

```bash
docker compose up --build
```

## Environment Variables

See `.env.example`:

```env
APP_NAME=GameOps-Agent
JWT_SECRET=dev-secret
DATABASE_URL=sqlite:///./gameops.db
OPENAI_API_KEY=
OPENAI_MODEL=gpt-4o-mini
```

## API Examples

### Register

```bash
curl -X POST http://127.0.0.1:8000/api/auth/register \
  -H "Content-Type: application/json" \
  -d '{"username":"alice","password":"123456"}'
```

### Login

```bash
curl -X POST http://127.0.0.1:8000/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username":"alice","password":"123456"}'
```

### Create Room

```bash
curl -X POST http://127.0.0.1:8000/api/game/rooms \
  -H "Authorization: Bearer <TOKEN>"
```

### View Metrics

```bash
curl http://127.0.0.1:8000/api/ops/metrics
```

### Run Diagnosis

```bash
curl -X POST http://127.0.0.1:8000/api/agent/diagnose \
  -H "Content-Type: application/json" \
  -d '{"question":"Why did latency increase recently?"}'
```

## Load Test

Use the built-in script to simulate concurrent players:

```bash
python scripts/load_test.py --users 100 --duration 30 --server http://127.0.0.1:8000
```

Useful signals to observe:

- Average, P95, and P99 latency
- Error and disconnect counts
- Room broadcast pressure
- Whether diagnosis output reflects the observed behavior

## Testing

```bash
pytest
```

## Demo Flow

If you want to present this as a portfolio project, a good demo order is:

1. Register and log in to obtain a token.
2. Create a room and open a WebSocket connection.
3. Send `join_room`, `move`, `chat`, and `ping` messages.
4. Open `/api/ops/metrics` and `/api/ops/logs` to show system behavior.
5. Run the load-test script and then call `/api/agent/diagnose`.

That gives you a clean story from business flow to real-time sync to observability
to AI-based diagnosis.

## Resume Bullets

**GameOps-Agent | AI-assisted operations diagnosis platform for multiplayer backends**

- Built a lightweight multiplayer backend MVP with FastAPI and WebSocket, covering authentication, room management, state sync, chat broadcast, and heartbeat handling
- Designed a load-test script to simulate concurrent virtual players and track average, P95, and P99 latency, error count, and disconnect behavior
- Implemented structured logging and runtime metrics to support room-level and player-level operational inspection
- Built an AI diagnosis agent that summarizes logs, metrics, and room state into actionable incident analysis and optimization suggestions
- Added Docker Compose support to improve reproducibility and project delivery quality

## Possible Next Steps

- Move hot room state to Redis for horizontal scaling
- Add Prometheus and Grafana for external observability
- Add finer-grained rate limiting and WebSocket message validation
- Expand automated test coverage and generate repeatable load-test reports
