# Project Publish Checklist

Use this checklist before publishing the project to GitHub or adding it to your resume.

## 1. Repository Basics

- Recommended repository name: `gameops-agent`
- Suggested repository description:
  `A FastAPI + WebSocket MVP for multiplayer game backend observability and AI diagnosis.`
- Suggested GitHub topics:
  `fastapi`, `websocket`, `game-server`, `python`, `observability`, `ai-agent`

## 2. Code and File Cleanup

- Make sure `.venv/`, database files, and cache directories are ignored
- Check that source files and docs do not contain broken text or mojibake
- Keep `.env` private and only publish `.env.example`

## 3. README Quality

- A new visitor should understand the project in under 30 seconds
- Startup steps, environment variables, and API examples should be easy to find
- State clearly that this is an MVP rather than a production-ready backend
- Add 1 to 3 screenshots if possible: Swagger, debug client, load-test output, or diagnosis results

## 4. Resume Positioning

- Emphasize the full chain: real-time communication, load testing, observability, and AI diagnosis
- In interviews, explain the business flow first, then logs and metrics, then the AI layer
- Avoid claiming it is a complete production game backend; call it a backend-oriented MVP

## 5. Final Checks Before Upload

- Run through registration, login, room creation, WebSocket connection, load test, and diagnosis at least once
- If your local environment is incomplete, document the setup steps clearly in the README
- Remove any hardcoded secrets, temporary files, and local-only debug artifacts
