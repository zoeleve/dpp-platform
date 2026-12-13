"""
Applies passport events to the local store and to Fuseki.

Only published DPPs are written to Fuseki, so a SPARQL query can never
reach a draft, however it is written.
"""
import asyncio
import json

from loguru import logger
from redis.exceptions import ResponseError

from app import fuseki
from app.snapshot import to_turtle
from app.store import Store
from app.visibility import PUBLIC, filter_snapshot

STREAM = "dpp.events"
GROUP = "semantic"
CONSUMER = "semantic-1"


async def sync_graph(dpp: dict) -> None:
    if not dpp["is_published"]:
        await fuseki.delete_graph(dpp["dpp_uuid"])
        return
    try:
        # Any logged-in user can query Fuseki, so only public submodels go there
        turtle = to_turtle(filter_snapshot(dpp, PUBLIC))
    except Exception:
        # Bad data must not block the stream, and no older version may stay visible
        logger.exception(f"Cannot convert DPP {dpp['dpp_uuid']} to RDF")
        await fuseki.delete_graph(dpp["dpp_uuid"])
        return
    await fuseki.put_graph(dpp["dpp_uuid"], turtle)


async def remove_stale_graphs(store: Store) -> None:
    for dpp_uuid in await store.stale():
        await fuseki.delete_graph(dpp_uuid)
        await store.forget_stale(dpp_uuid)


async def handle(event: dict, store: Store) -> None:
    try:
        kind, data = event["type"], json.loads(event["data"])
        dpp_id = data["id"]
    except (KeyError, TypeError, ValueError):
        logger.error(f"Ignoring malformed event: {event}")
        return

    if kind == "dpp.upserted":
        await store.save(data)
        await sync_graph(data)
    elif kind == "dpp.deleted":
        await store.delete(dpp_id)
    else:
        logger.warning(f"Ignoring unknown event type: {kind}")
    await remove_stale_graphs(store)


async def run(store: Store) -> None:
    redis = store.redis
    while True:
        try:
            # Fuseki data is disposable: recreate the dataset and reload it from the store
            await fuseki.ensure_dataset()
            try:
                await redis.xgroup_create(STREAM, GROUP, id="0", mkstream=True)
            except ResponseError as e:
                if "BUSYGROUP" not in str(e):
                    raise
            await remove_stale_graphs(store)
            for dpp in await store.all():
                await sync_graph(dpp)
            logger.info("Semantic consumer ready")

            last_id = "0"  # first retry what was delivered but never acknowledged
            while True:
                response = await redis.xreadgroup(GROUP, CONSUMER, {STREAM: last_id}, count=10, block=5000)
                entries = response[0][1] if response else []
                if last_id == "0" and not entries:
                    last_id = ">"
                    continue
                for entry_id, event in entries:
                    await handle(event, store)
                    await redis.xack(STREAM, GROUP, entry_id)
        except asyncio.CancelledError:
            raise
        except Exception as e:
            logger.error(f"Semantic consumer failed, retrying: {e}")
            await asyncio.sleep(3)
