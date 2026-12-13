"""passport trusts only tokens signed by auth. Needs no database."""
import pytest
from fastapi import HTTPException
from fastapi.security import HTTPAuthorizationCredentials
from jose import jwt

from app.configs.config import settings
from app.configs.roles import Role
from app.utils.jwt_handler import get_current_active_user
from tests.keys import make_key_pair, make_token

PRIVATE, PUBLIC = make_key_pair()
CLAIMS = {"sub": "owner", "user_id": 1, "role": "user"}


@pytest.fixture(autouse=True)
def public_key(tmp_path, monkeypatch):
    path = tmp_path / "jwt_public.pem"
    path.write_text(PUBLIC)
    monkeypatch.setattr(settings, "JWT_PUBLIC_KEY_FILE", str(path))


async def user_for(token):
    return await get_current_active_user(HTTPAuthorizationCredentials(scheme="Bearer", credentials=token))


async def test_identity_comes_from_the_token():
    user = await user_for(make_token(PRIVATE, **CLAIMS))
    assert (user.id, user.username, user.role) == (1, "owner", Role.USER)


@pytest.mark.parametrize("token", [
    make_token(make_key_pair()[0], **CLAIMS),                       # another key
    make_token(PRIVATE, minutes=-1, **CLAIMS),                      # expired
    make_token(PRIVATE, sub="owner", role="user"),                  # no user_id
    make_token(PRIVATE, sub="owner", user_id=1, role="superuser"),  # unknown role
    jwt.encode(CLAIMS, "some-shared-secret", algorithm="HS256"),
])
async def test_rejects(token):
    with pytest.raises(HTTPException) as error:
        await user_for(token)
    assert error.value.status_code == 401
