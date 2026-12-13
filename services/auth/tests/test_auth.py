"""Tokens, login and account guards. Uses throwaway keys and in-memory SQLite."""
from datetime import datetime, timedelta, timezone

import pytest
from fastapi import HTTPException
from fastapi.security import HTTPAuthorizationCredentials
from httpx import ASGITransport, AsyncClient
from jose import jwt, JWTError
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.configs.config import settings
from app.configs.roles import Role
from app.db.database_postgre import get_db
from app.main import app
from app.models.user import User
from app.utils import tokens
from app.utils.auth import get_current_user
from app.utils.jwt_handler import get_current_active_user
from app.utils.security import hash_password
from scripts.generate_jwt_keys import main as generate_keys


@pytest.fixture(autouse=True)
def keys(tmp_path, monkeypatch):
    generate_keys(str(tmp_path))
    monkeypatch.setattr(settings, "JWT_PRIVATE_KEY_FILE", str(tmp_path / "jwt_private.pem"))
    monkeypatch.setattr(settings, "JWT_PUBLIC_KEY_FILE", str(tmp_path / "jwt_public.pem"))
    return tmp_path


class AsyncSessionAdapter:
    def __init__(self, session):
        self.session = session

    async def execute(self, statement):
        return self.session.execute(statement)


@pytest.fixture
def db():
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    User.__table__.create(engine)
    with Session(engine) as session:
        session.add(User(id=1, username="owner", email="o@example.com",
                         hashed_password=hash_password("test-only"), role=Role.USER))
        session.commit()
        yield AsyncSessionAdapter(session)


def claims(**overrides):
    return {"sub": "owner", "user_id": 1, "role": "user", **overrides}


def bearer(**overrides):
    token = tokens.create_access_token(claims(**overrides))
    return HTTPAuthorizationCredentials(scheme="Bearer", credentials=token)


def test_round_trip():
    token = tokens.create_access_token(claims())
    assert jwt.get_unverified_header(token)["alg"] == "RS256"
    assert tokens.decode_access_token(token)["user_id"] == 1


def test_rejects_token_without_user_id():
    with pytest.raises(JWTError):
        tokens.decode_access_token(tokens.create_access_token({"sub": "owner"}))


def test_rejects_hs256_token():
    expire = datetime.now(timezone.utc) + timedelta(minutes=5)
    token = jwt.encode(claims(exp=expire), "some-shared-secret", algorithm="HS256")
    with pytest.raises(JWTError):
        tokens.decode_access_token(token)


@pytest.mark.parametrize("dependency", [get_current_user, get_current_active_user])
@pytest.mark.parametrize("overrides", [{"user_id": 2}, {"sub": "someone-else"}])
async def test_rejects_token_that_matches_no_user(dependency, overrides, db):
    with pytest.raises(HTTPException) as error:
        await dependency(bearer(**overrides), db)
    assert error.value.status_code == 401


@pytest.mark.parametrize("dependency", [get_current_user, get_current_active_user])
async def test_refuses_inactive_user(dependency, db):
    db.session.get(User, 1).is_active = False
    db.session.commit()
    with pytest.raises(HTTPException) as error:
        await dependency(bearer(), db)
    assert error.value.status_code == 400


async def test_login_then_me(db):
    app.dependency_overrides[get_db] = lambda: db
    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            wrong = await client.post("/auth/login", json={"username": "owner", "password": "no"})
            login = await client.post("/auth/login", json={"username": "owner", "password": "test-only"})
            token = login.json()["access_token"]
            me = await client.get("/auth/me", headers={"Authorization": f"Bearer {token}"})
    finally:
        app.dependency_overrides = {}
    assert wrong.status_code == 401
    assert me.json()["id"] == 1 and tokens.decode_access_token(token)["role"] == "user"
