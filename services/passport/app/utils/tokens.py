"""
Verification of access tokens (RS256) with the public key.
Only the auth service can create them.
"""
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
    """Fail at startup, not at the first request, when the key file is missing."""
    _read_key(settings.JWT_PUBLIC_KEY_FILE)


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
