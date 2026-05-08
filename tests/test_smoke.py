from fastapi.testclient import TestClient
from sqlalchemy import delete

from app.database import SessionLocal
from app.models import User
from app.main import app

client = TestClient(app)


def test_health():
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


def test_register_login_and_metrics():
    username = "test_user_smoke"
    password = "123456"

    r = client.post("/api/auth/register", json={"username": username, "password": password})
    assert r.status_code in (200, 400)

    r = client.post("/api/auth/login", json={"username": username, "password": password})
    assert r.status_code == 200
    token = r.json()["token"]

    r = client.post("/api/game/rooms", headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 200
    assert "room_id" in r.json()

    r = client.get("/api/ops/metrics")
    assert r.status_code == 200
    assert "online_players" in r.json()


def test_duplicate_register_returns_400():
    username = "test_duplicate_user"
    password = "123456"

    with SessionLocal() as db:
        db.execute(delete(User).where(User.username == username))
        db.commit()

    first = client.post("/api/auth/register", json={"username": username, "password": password})
    assert first.status_code == 200

    second = client.post("/api/auth/register", json={"username": username, "password": password})
    assert second.status_code == 400
    assert second.json()["detail"] == "username already exists"


def test_http_token_requires_existing_user():
    username = "test_deleted_user"
    password = "123456"

    r = client.post("/api/auth/register", json={"username": username, "password": password})
    assert r.status_code in (200, 400)

    login = client.post("/api/auth/login", json={"username": username, "password": password})
    assert login.status_code == 200
    token = login.json()["token"]

    with SessionLocal() as db:
        db.execute(delete(User).where(User.username == username))
        db.commit()

    state = client.get("/api/game/state", headers={"Authorization": f"Bearer {token}"})
    assert state.status_code == 401
