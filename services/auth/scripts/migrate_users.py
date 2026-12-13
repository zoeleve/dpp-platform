"""
One-time copy of users from the old shared database into the auth database.
Ids and password hashes are kept, so existing logins and DPP owners still match.
The source table is only read.

    docker compose exec auth python -m scripts.migrate_users
"""
import asyncio
import os
import sys

from app.db.ensure_database import connect

COLUMNS = "id, username, email, full_name, hashed_password, role, subrole, is_active"


async def main():
    source = await connect(os.getenv("SOURCE_DB", "dpp"))
    target = await connect(os.getenv("POSTGRES_DB", "auth"))
    try:
        if await target.fetchval("SELECT count(*) FROM users"):
            sys.exit("The auth database already has users, nothing copied.")
        rows = await source.fetch(f"SELECT {COLUMNS} FROM users ORDER BY id")
        async with target.transaction():
            await target.executemany(
                f"INSERT INTO users ({COLUMNS}) VALUES ($1, $2, $3, $4, $5, $6, $7, $8)",
                [tuple(row.values()) for row in rows],
            )
            # New ids continue after every id ever handed out, so none is reused
            last_id = await source.fetchval("SELECT last_value FROM users_id_seq")
            await target.fetchval("SELECT setval('users_id_seq', $1)", last_id)
        print(f"Copied {len(rows)} users")
    finally:
        await source.close()
        await target.close()


if __name__ == "__main__":
    asyncio.run(main())
