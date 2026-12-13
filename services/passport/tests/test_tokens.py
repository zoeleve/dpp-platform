"""RS256 access tokens. Uses throwaway keys and needs no database."""
from datetime import datetime, timedelta, timezone

import pytest
from fastapi import HTTPException
from fastapi.security import HTTPAuthorizationCredentials
from jose import jwt, JWTError
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.configs.config import settings
from app.configs.roles import Role
from app.models.user import User
from app.utils import tokens
from app.utils.auth import get_current_user
from app.utils.jwt_handler import get_current_active_user
from scripts.generate_jwt_keys import main as generate_keys


@pytest.fixture(autouse=True)
def keys(tmp_path, monkeypatch):
    generate_keys(str(tmp_path))
    monkeypatch.setattr(settings, "JWT_PRIVATE_KEY_FILE", str(tmp_path / "jwt_private.pem"))
    monkeypatch.setattr(settings, "JWT_PUBLIC_KEY_FILE", str(tmp_path / "jwt_public.pem"))
    return tmp_path


def claims(**overrides):
    return {"sub": "owner", "user_id": 1, "role": "user", **overrides}


def test_round_trip():
    token = tokens.create_access_token(claims())
    assert jwt.get_unverified_header(token)["alg"] == "RS256"
    assert tokens.decode_access_token(token)["user_id"] == 1


def test_rejects_token_without_user_id():
    token = tokens.create_access_token({"sub": "owner"})
    with pytest.raises(JWTError):
        tokens.decode_access_token(token)


def test_rejects_expired_token(monkeypatch):
    monkeypatch.setattr(settings, "ACCESS_TOKEN_EXPIRE_MINUTES", -1)
    with pytest.raises(JWTError):
        tokens.decode_access_token(tokens.create_access_token(claims()))


def test_rejects_hs256_token():
    expire = datetime.now(timezone.utc) + timedelta(minutes=5)
    token = jwt.encode(claims(exp=expire), "some-shared-secret", algorithm="HS256")
    with pytest.raises(JWTError):
        tokens.decode_access_token(token)


def test_rejects_token_signed_with_another_key(tmp_path, monkeypatch):
    token = tokens.create_access_token(claims())
    other = tmp_path / "other"
    generate_keys(str(other))
    monkeypatch.setattr(settings, "JWT_PUBLIC_KEY_FILE", str(other / "jwt_public.pem"))
    with pytest.raises(JWTError):
        tokens.decode_access_token(token)


class AsyncSessionAdapter:
    def __init__(self, session):
        self.session = session

    async def execute(self, statement):
        return self.session.execute(statement)


@pytest.fixture
def db():
    engine = create_engine("sqlite://")
    User.__table__.create(engine)
    with Session(engine) as session:
        session.add(User(id=1, username="owner", email="o@example.com",
                         hashed_password="x", role=Role.USER))
        session.commit()
        yield AsyncSessionAdapter(session)


def bearer(**overrides):
    token = tokens.create_access_token(claims(**overrides))
    return HTTPAuthorizationCredentials(scheme="Bearer", credentials=token)


@pytest.mark.parametrize("dependency", [get_current_user, get_current_active_user])
async def test_resolves_user_from_token(dependency, db):
    assert (await dependency(bearer(), db)).id == 1


@pytest.mark.parametrize("dependency", [get_current_user, get_current_active_user])
@pytest.mark.parametrize("overrides", [{"user_id": 2}, {"sub": "someone-else"}])
async def test_rejects_token_that_matches_no_user(dependency, overrides, db):
    with pytest.raises(HTTPException) as error:
        await dependency(bearer(**overrides), db)
    assert error.value.status_code == 401
