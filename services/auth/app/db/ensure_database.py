import asyncpg

from app.configs.config import settings


def connect(database: str):
    return asyncpg.connect(
        user=settings.POSTGRES_USER,
        password=settings.POSTGRES_PASSWORD,
        host=settings.POSTGRES_SERVER,
        port=int(settings.POSTGRES_PORT),
        database=database,
        statement_cache_size=0,
    )


async def ensure_database() -> None:
    """Creates this service's database on first start."""
    connection = await connect("postgres")
    try:
        if not await connection.fetchval("SELECT 1 FROM pg_database WHERE datname = $1", settings.POSTGRES_DB):
            await connection.execute(f'CREATE DATABASE "{settings.POSTGRES_DB}"')
    finally:
        await connection.close()
