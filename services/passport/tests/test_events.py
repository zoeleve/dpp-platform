import json
from datetime import datetime

from app.events import publisher
from app.models.dpp import DPP
from tests.conftest import real_publish


DPP_ROW = DPP(id=7, dpp_uuid="abc", owner_id=1, is_published=True, title="T",
              dpp_data={"manufacturer": "Acme"}, created_at=datetime(2026, 1, 1))


async def test_publishes_full_snapshot(monkeypatch):
    sent = []

    class Redis:
        async def xadd(self, stream, fields, **kwargs):
            sent.append((stream, fields))

    monkeypatch.setattr(publisher, "redis_client", Redis())
    await real_publish("dpp.upserted", publisher.snapshot(DPP_ROW))
    stream, fields = sent[0]
    assert stream == "dpp.events" and fields["type"] == "dpp.upserted"
    assert json.loads(fields["data"])["dpp_uuid"] == "abc"


async def test_publish_failure_does_not_raise(monkeypatch):
    class Down:
        async def xadd(self, *args, **kwargs):
            raise ConnectionError("redis is down")

    monkeypatch.setattr(publisher, "redis_client", Down())
    await real_publish("dpp.deleted", {"id": 7})
