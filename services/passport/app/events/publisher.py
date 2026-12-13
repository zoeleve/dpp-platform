"""
Tells other services that a DPP changed. Call it after the database commit.

A publish failure is logged and never fails the request.
`python -m scripts.publish_all_dpps` sends the current state again.
"""
import json

from loguru import logger
from redis.asyncio import Redis

from app.configs.config import settings

STREAM = "dpp.events"

redis_client = Redis.from_url(settings.REDIS_URL, socket_connect_timeout=1, socket_timeout=2)


def snapshot(dpp) -> dict:
    """The full state other services may rely on. `id` never changes, `dpp_uuid` can."""
    return {
        "id": dpp.id,
        "dpp_uuid": dpp.dpp_uuid,
        "owner_id": dpp.owner_id,
        "is_published": bool(dpp.is_published),
        "title": dpp.title,
        "dpp_data": dpp.dpp_data,
        "created_at": dpp.created_at.isoformat() if dpp.created_at else None,
    }


async def _publish(event_type: str, data: dict) -> None:
    try:
        await redis_client.xadd(
            STREAM, {"type": event_type, "data": json.dumps(data)}, maxlen=100_000, approximate=True
        )
    except Exception as e:
        logger.error(f"Could not publish {event_type} for DPP {data['id']}: {e}")


async def publish_dpp_upserted(dpp) -> None:
    await _publish("dpp.upserted", snapshot(dpp))


async def publish_dpp_deleted(dpp_id: int) -> None:
    await _publish("dpp.deleted", {"id": dpp_id})
