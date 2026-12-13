from jose import JWTError
from app.utils.tokens import create_access_token, decode_access_token
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.ext.asyncio import AsyncSession
from app.db.database_postgre import get_db
from app.models.user import User
from app.schemas.user import UserResponse
from sqlalchemy import select

security = HTTPBearer()

async def get_current_active_user(credentials: HTTPAuthorizationCredentials = Depends(security), db: AsyncSession = Depends(get_db)) -> User:
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    token = credentials.credentials
    try:
        payload = decode_access_token(token)
    except JWTError:
        raise credentials_exception
    
    result = await db.execute(select(User).filter(User.id == payload["user_id"], User.username == payload["sub"]))
    user = result.scalar_one_or_none()

    if user is None:
        raise credentials_exception

    if not user.is_active:
        raise HTTPException(status_code=400, detail="Inactive user")

    # Return the ORM object directly so we can access all fields (like role)
    return user
