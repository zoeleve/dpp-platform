"""The public link of a passport: who can create it and what a stranger sees."""
import pytest

from app.routers import dpp_public
from tests.test_history import OWNER, PLAIN, TECHNICIAN, VIEWER, api, create  # noqa: F401


async def share(api, url):
    await api(OWNER, "PUT", f"{url}/publish")
    response = await api(OWNER, "GET", f"{url}/public-link")
    assert response.status_code == 200, response.text
    return response.json()


async def public(api, path):
    """A request with nobody logged in: the public routes do not ask who it is."""
    return await api(None, "GET", f"/dpp/public/{path}")


async def test_publishing_creates_the_link(api):
    url = await create(api)
    assert (await api(OWNER, "GET", f"{url}/public-link")).json() == {"token": None, "url": None}
    token = (await share(api, url))["token"]
    assert (await public(api, token)).status_code == 200


async def test_link_is_stable_and_carries_the_page_url(api):
    url = await create(api)
    link = await share(api, url)
    assert link["url"] == f"http://test/p/{link['token']}"
    assert (await share(api, url))["token"] == link["token"]


async def test_stranger_sees_product_and_events_but_no_names_or_notes(api):
    url = await create(api)
    token = (await share(api, url))["token"]
    await api(TECHNICIAN, "POST", f"{url}/events", json={"event_type": "repair", "location": "Athens",
                                                     "description": "seal lot S-311"})
    await api(OWNER, "POST", f"{url}/events", json={"event_type": "note", "description": "internal"})

    response = await public(api, token)
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["product_id"] == "pump-1"
    assert body["submodels"][0]["submodelElements"] == {"co2": "10"}
    assert [e["event_type"] for e in body["events"]] == ["repair"]
    assert body["events"][0]["actor_subrole"] == "technician"
    assert "actor_name" not in body["events"][0]
    assert "internal" not in response.text and "owner_id" not in response.text
    assert "S-311" not in response.text


async def test_unpublishing_closes_the_link(api):
    url = await create(api)
    token = (await share(api, url))["token"]
    await api(OWNER, "PUT", f"{url}/unpublish")
    assert (await public(api, token)).status_code == 404
    assert (await public(api, f"{token}/qr.svg")).status_code == 404


async def test_republishing_keeps_the_link(api):
    url = await create(api)
    token = (await share(api, url))["token"]
    await api(OWNER, "PUT", f"{url}/unpublish")
    assert (await share(api, url))["token"] == token


async def test_find_by_product_id(api):
    url = await create(api)
    missing = await api(None, "GET", "/dpp/public-lookup", params={"product_id": "pump-1"})
    assert missing.status_code == 404
    token = (await share(api, url))["token"]
    found = await api(None, "GET", "/dpp/public-lookup", params={"product_id": "pump-1"})
    assert found.json() == {"token": token}
    for wrong in ("pump", "pump-%", "PUMP-1"):
        assert (await api(None, "GET", "/dpp/public-lookup", params={"product_id": wrong})).status_code == 404


async def test_reader_who_logs_in_is_sent_to_the_passport(api):
    url = await create(api)
    token = (await share(api, url))["token"]
    assert (await api(PLAIN, "GET", f"/dpp/public/{token}/passport")).json() == {"id": int(url.split("/")[-1])}


async def test_qr_code_is_an_svg(api):
    url = await create(api)
    token = (await share(api, url))["token"]
    response = await public(api, f"{token}/qr.svg")
    assert response.headers["content-type"].startswith("image/svg+xml")
    assert "<svg" in response.text


async def test_only_referenced_files_are_served(api, tmp_path, monkeypatch):
    monkeypatch.setattr(dpp_public, "STATIC_DIR", tmp_path)
    (tmp_path / "pump-1").mkdir()
    (tmp_path / "pump-1" / "photo.png").write_bytes(b"image")
    (tmp_path / "pump-1" / "source.xml").write_bytes(b"secret")
    url = await create(api)
    await api(OWNER, "PUT", url, json={
        "submodels": [{"idShort": "Docs", "submodelElements": {"photo": "/dpp/files/static/pump-1/photo.png"}}],
    })
    token = (await share(api, url))["token"]

    body = (await public(api, token)).json()
    assert body["submodels"][0]["submodelElements"]["photo"] == f"/dpp/public/{token}/files/photo.png"
    assert (await public(api, f"{token}/files/photo.png")).content == b"image"
    assert (await public(api, f"{token}/files/source.xml")).status_code == 404
