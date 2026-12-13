"""
This service's own copy of the DPPs, built from passport events and kept in Redis.
It is what access checks and graph rendering read.
"""
import json
from typing import Optional

from redis.asyncio import Redis

from app.config import settings

DPPS = "semantic:dpps"      # hash: id -> snapshot
UUIDS = "semantic:uuids"    # hash: dpp_uuid -> id
STALE = "semantic:stale"    # set: graphs still to be removed from Fuseki


class Store:
    def __init__(self, redis: Redis):
        self.redis = redis

    async def get(self, dpp_id: int) -> Optional[dict]:
        raw = await self.redis.hget(DPPS, str(dpp_id))
        return json.loads(raw) if raw else None

    async def get_by_uuid(self, dpp_uuid: str) -> Optional[dict]:
        dpp_id = await self.redis.hget(UUIDS, dpp_uuid)
        return await self.get(int(dpp_id)) if dpp_id else None

    async def all(self) -> list:
        return [json.loads(raw) for raw in await self.redis.hvals(DPPS)]

    async def save(self, dpp: dict) -> None:
        previous = await self.get(dpp["id"])
        if previous and previous["dpp_uuid"] != dpp["dpp_uuid"]:
            await self.redis.sadd(STALE, previous["dpp_uuid"])
            await self.redis.hdel(UUIDS, previous["dpp_uuid"])
        await self.redis.srem(STALE, dpp["dpp_uuid"])
        await self.redis.hset(DPPS, str(dpp["id"]), json.dumps(dpp))
        await self.redis.hset(UUIDS, dpp["dpp_uuid"], str(dpp["id"]))

    async def delete(self, dpp_id: int) -> None:
        previous = await self.get(dpp_id)
        if previous:
            await self.redis.sadd(STALE, previous["dpp_uuid"])
            await self.redis.hdel(UUIDS, previous["dpp_uuid"])
            await self.redis.hdel(DPPS, str(dpp_id))

    async def stale(self) -> list:
        return list(await self.redis.smembers(STALE))

    async def forget_stale(self, dpp_uuid: str) -> None:
        await self.redis.srem(STALE, dpp_uuid)


redis_client = Redis.from_url(settings.REDIS_URL, decode_responses=True)


def get_store() -> Store:
    return Store(redis_client)
