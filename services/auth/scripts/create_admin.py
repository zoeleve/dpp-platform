"""
Creates an admin account, or makes an existing user an admin. There is no open sign
up, so this is how the first account is made. Asks for the password.

    docker compose exec auth python -m scripts.create_admin <username> <email>
"""
import asyncio
import getpass
import sys

from sqlalchemy import select

from app.configs.roles import Role
from app.db.database_postgre import AsyncSessionLocal, engine
from app.models.user import User
from app.utils.security import hash_password


async def main(username: str, email: str) -> None:
    async with AsyncSessionLocal() as db:
        user = (await db.execute(select(User).where(User.username == username))).scalar_one_or_none()
        if user:
            user.role = Role.ADMIN.value
            print(f"{username} is now an admin. Their password is unchanged.")
        else:
            password = getpass.getpass("Password: ")
            if len(password) < 8 or password != getpass.getpass("Repeat password: "):
                sys.exit("The two passwords must match and have at least 8 characters.")
            db.add(User(username=username, email=email, hashed_password=hash_password(password),
                        role=Role.ADMIN.value))
            print(f"Admin {username} created.")
        await db.commit()
    await engine.dispose()


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit("Usage: python -m scripts.create_admin <username> <email>")
    asyncio.run(main(sys.argv[1], sys.argv[2]))
