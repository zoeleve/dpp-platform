"""History of a passport, on in-memory SQLite with the current user injected."""
from datetime import date, timedelta

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import create_engine
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.ext.compiler import compiles
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.configs.roles import Role
from app.db.database_postgre import Base, get_db
from app.main import app
from app.models.user import User
from app.routers import dpp_json
from app.utils.jwt_handler import get_current_active_user


@compiles(JSONB, "sqlite")
def _jsonb_on_sqlite(element, compiler, **kw):
    return "JSON"


OWNER = User(id=1, username="owner", role=Role.USER)
TECHNICIAN = User(id=2, username="tech", role=Role.USER, subrole="technician")
PLAIN = User(id=3, username="plain", role=Role.USER)
VIEWER = User(id=4, username="viewer", role=Role.VIEWER, subrole="technician")


class AsyncSessionAdapter:
    def __init__(self, session):
        self.session = session

    async def get(self, *args):
        return self.session.get(*args)

    async def execute(self, statement):
        return self.session.execute(statement)

    def add(self, obj):
        self.session.add(obj)

    async def flush(self):
        self.session.flush()

    async def commit(self):
        self.session.commit()

    async def delete(self, obj):
        self.session.delete(obj)

    async def refresh(self, obj):
        self.session.refresh(obj)


@pytest.fixture
def api(monkeypatch):
    async def no_publish(*args):
        pass
    monkeypatch.setattr(dpp_json, "publish_dpp_upserted", no_publish)

    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        app.dependency_overrides[get_db] = lambda: AsyncSessionAdapter(session)

        async def call(user, method, path, **kwargs):
            app.dependency_overrides[get_current_active_user] = lambda: user
            async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
                return await client.request(method, path, **kwargs)

        yield call
    app.dependency_overrides.clear()


async def create(api):
    response = await api(OWNER, "POST", "/dpp/json/", json={
        "title": "Pump", "product_id": "pump-1", "manufacturer": "Acme",
        "submodels": [{"idShort": "Carbon", "submodelElements": {"co2": "10"}}],
    })
    assert response.status_code == 200, response.text
    return f"/dpp/json/{response.json()['id']}"


async def history(api, user, url):
    response = await api(user, "GET", f"{url}/events")
    assert response.status_code == 200, response.text
    return response.json()


async def test_edits_are_recorded_field_by_field(api):
    url = await create(api)
    await api(OWNER, "PUT", url, json={
        "manufacturer": "Acme",
        "submodels": [{"idShort": "Carbon", "submodelElements": {"co2": "8"}}],
    })
    events = (await history(api, OWNER, url))["events"]
    assert [e["event_type"] for e in events] == ["updated", "created"]
    assert events[0]["changes"] == [{"field": "submodels.Carbon.co2", "old": "10", "new": "8"}]


async def test_saving_without_changes_records_nothing(api):
    url = await create(api)
    await api(OWNER, "PUT", url, json={"manufacturer": "Acme"})
    assert len((await history(api, OWNER, url))["events"]) == 1


async def test_others_do_not_see_edits(api):
    url = await create(api)
    await api(OWNER, "PUT", url, json={"manufacturer": "Secret supplier"})
    await api(OWNER, "PUT", f"{url}/publish")
    types = [e["event_type"] for e in (await history(api, PLAIN, url))["events"]]
    assert types == ["published", "created"]


async def test_technician_records_a_repair_only_on_a_published_dpp(api):
    url = await create(api)
    repair = {"event_type": "repair", "location": "Athens"}
    assert (await api(TECHNICIAN, "POST", f"{url}/events", json=repair)).status_code == 403

    await api(OWNER, "PUT", f"{url}/publish")
    response = await api(TECHNICIAN, "POST", f"{url}/events", json=repair)
    assert response.status_code == 201, response.text
    assert response.json()["actor_name"] == "tech"
    assert (await history(api, TECHNICIAN, url))["can_add"] == ["repair"]


@pytest.mark.parametrize("user,event_type", [(TECHNICIAN, "recycling"), (PLAIN, "repair"), (VIEWER, "repair")])
async def test_refused_events(api, user, event_type):
    url = await create(api)
    await api(OWNER, "PUT", f"{url}/publish")
    response = await api(user, "POST", f"{url}/events", json={"event_type": event_type})
    assert response.status_code == 403


@pytest.mark.parametrize("body", [
    {"event_type": "published"},
    {"event_type": "note", "occurred_on": str(date.today() + timedelta(days=2))},
])
async def test_invalid_events(api, body):
    url = await create(api)
    assert (await api(OWNER, "POST", f"{url}/events", json=body)).status_code == 422
