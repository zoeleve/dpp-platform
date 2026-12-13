"""
Token verification with the public key only. There is no user table here:
identity and role come from the token.
"""
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from jose import jwt, JWTError

from app.config import settings

security = HTTPBearer()


@dataclass(frozen=True)
class CurrentUser:
    id: int
    username: str
    role: str
    subrole: str = ""

    @property
    def is_admin(self) -> bool:
        return self.role == "admin"


@lru_cache
def read_key(path: str) -> str:
    return Path(path).read_text(encoding="utf-8")


def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)) -> CurrentUser:
    try:
        payload = jwt.decode(
            credentials.credentials,
            read_key(settings.JWT_PUBLIC_KEY_FILE),
            algorithms=["RS256"],
            options={"require_exp": True, "require_sub": True},
        )
        if not isinstance(payload.get("user_id"), int):
            raise JWTError("Token has no user_id")
    except JWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Could not validate credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return CurrentUser(payload["user_id"], payload["sub"], payload.get("role", ""), payload.get("subrole") or "")
