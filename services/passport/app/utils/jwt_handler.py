from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from jose import JWTError

from app.configs.roles import Role
from app.models.user import User
from app.utils.tokens import decode_access_token

security = HTTPBearer()


async def get_current_active_user(credentials: HTTPAuthorizationCredentials = Depends(security)) -> User:
    try:
        payload = decode_access_token(credentials.credentials)
        return User(id=payload["user_id"], username=payload["sub"], role=Role(payload.get("role")),
                    subrole=payload.get("subrole"))
    except (JWTError, ValueError):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Could not validate credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )
