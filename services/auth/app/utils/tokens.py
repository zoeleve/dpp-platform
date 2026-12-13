"""
Signing and verification of access tokens (RS256).

Only the service that handles login needs the private key.
Everything else verifies tokens with the public key.
"""
from datetime import datetime, timedelta, timezone
from functools import lru_cache
from pathlib import Path

from jose import jwt, JWTError

from app.configs.config import settings

# Fixed in code so that configuration or a token header can never downgrade it
ALGORITHM = "RS256"


@lru_cache
def _read_key(path: str) -> str:
    return Path(path).read_text(encoding="utf-8")


def load_keys() -> None:
    """Fail at startup, not at the first login, when a key file is missing."""
    _read_key(settings.JWT_PRIVATE_KEY_FILE)
    _read_key(settings.JWT_PUBLIC_KEY_FILE)


def create_access_token(data: dict) -> str:
    expire = datetime.now(timezone.utc) + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    return jwt.encode(
        {**data, "exp": expire},
        _read_key(settings.JWT_PRIVATE_KEY_FILE),
        algorithm=ALGORITHM,
    )


def decode_access_token(token: str) -> dict:
    """Returns the claims, or raises JWTError."""
    payload = jwt.decode(
        token,
        _read_key(settings.JWT_PUBLIC_KEY_FILE),
        algorithms=[ALGORITHM],
        options={"require_exp": True, "require_sub": True},
    )
    if not isinstance(payload.get("user_id"), int):
        raise JWTError("Token has no user_id")
    return payload
