"""
Publishes the current state of every DPP, to fill or repair the semantic service.

    docker compose exec backend python -m scripts.publish_all_dpps
"""
import asyncio

from sqlalchemy import select

from app.db.database_postgre import AsyncSessionLocal, engine
from app.events.publisher import publish_dpp_upserted, redis_client
from app.models.dpp import DPP
from app.models.user import User  # noqa: F401  (registers the table dpps refers to)


async def main():
    await redis_client.ping()  # fail loudly instead of logging every DPP
    async with AsyncSessionLocal() as db:
        dpps = (await db.execute(select(DPP))).scalars().all()
    for dpp in dpps:
        await publish_dpp_upserted(dpp)
    print(f"Published {len(dpps)} DPPs")
    await redis_client.aclose()
    await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
