"""Events in, access rules out. No Redis or Fuseki needed."""
import json

import pytest
from httpx import ASGITransport, AsyncClient

from app import consumer, fuseki
from app.auth import CurrentUser, get_current_user
from app.main import app
from app.store import Store, get_store


class FakeRedis:
    def __init__(self):
        self.hashes, self.sets = {}, {}

    async def hget(self, name, key):
        return self.hashes.get(name, {}).get(key)

    async def hset(self, name, key, value):
        self.hashes.setdefault(name, {})[key] = value

    async def hdel(self, name, key):
        self.hashes.get(name, {}).pop(key, None)

    async def hvals(self, name):
        return list(self.hashes.get(name, {}).values())

    async def sadd(self, name, value):
        self.sets.setdefault(name, set()).add(value)

    async def srem(self, name, value):
        self.sets.get(name, set()).discard(value)

    async def smembers(self, name):
        return set(self.sets.get(name, set()))


@pytest.fixture
def graphs(monkeypatch):
    stored = {}

    async def put_graph(uuid, turtle):
        stored[uuid] = turtle

    async def delete_graph(uuid):
        stored.pop(uuid, None)

    async def query(sparql):
        return []

    monkeypatch.setattr(fuseki, "put_graph", put_graph)
    monkeypatch.setattr(fuseki, "delete_graph", delete_graph)
    monkeypatch.setattr(fuseki, "query", query)
    return stored


@pytest.fixture
def store():
    return Store(FakeRedis())


def snapshot(**overrides):
    return {"id": 1, "dpp_uuid": "abc", "owner_id": 10, "is_published": True, "title": "Battery",
            "dpp_data": {"manufacturer": "Acme"}, "created_at": "2026-01-01T10:00:00", **overrides}


async def upsert(store, **overrides):
    await consumer.handle({"type": "dpp.upserted", "data": json.dumps(snapshot(**overrides))}, store)


async def test_only_published_dpps_reach_fuseki(store, graphs):
    await upsert(store, is_published=False)
    assert graphs == {}
    await upsert(store)
    assert "Acme" in graphs["abc"]
    await upsert(store, is_published=False)
    assert graphs == {}


async def test_rename_and_delete_remove_old_graphs(store, graphs):
    await upsert(store)
    await upsert(store, dpp_uuid="new")
    assert list(graphs) == ["new"]
    assert await store.get_by_uuid("abc") is None
    await consumer.handle({"type": "dpp.deleted", "data": '{"id": 1}'}, store)
    assert graphs == {} and await store.get(1) is None


async def test_malformed_event_is_ignored(store, graphs):
    await consumer.handle({"type": "dpp.upserted", "data": "not json"}, store)
    assert await store.all() == []


async def call(store, user, method, path, **kwargs):
    app.dependency_overrides = {get_store: lambda: store, get_current_user: lambda: user}
    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            return (await client.request(method, path, **kwargs)).status_code
    finally:
        app.dependency_overrides = {}


OWNER = CurrentUser(10, "owner", "user")
OTHER = CurrentUser(11, "other", "user")
ADMIN = CurrentUser(12, "admin", "admin")


@pytest.mark.parametrize("user, expected", [(OWNER, 200), (ADMIN, 200), (OTHER, 403)])
async def test_draft_graph_access(store, graphs, user, expected):
    await upsert(store, is_published=False)
    assert await call(store, user, "GET", "/dpp/sparql/graph/1") == expected


async def test_query_rules(store, graphs):
    await upsert(store)
    await upsert(store, id=2, dpp_uuid="draft", is_published=False)
    named = "SELECT * WHERE {{ GRAPH <http://dpp-platform.org/dpp/{}> {{ ?s ?p ?o }} }}"
    for user, sparql, expected in [
        (OTHER, named.format("abc"), 200),
        (OTHER, named.format("draft"), 403),
        (OTHER, "SELECT * WHERE { ?s ?p ?o }", 403),
        (ADMIN, "SELECT * WHERE { ?s ?p ?o }", 200),
        (ADMIN, "DELETE WHERE { ?s ?p ?o }", 400),
    ]:
        assert await call(store, user, "POST", "/dpp/sparql/query", json={"query": sparql}) == expected


async def test_token_is_required(store):
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        assert (await client.get("/dpp/sparql/graph/1")).status_code in (401, 403)
