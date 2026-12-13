"""What each reader gets of a published passport."""
import pytest

from app.routers import dpp_file, dpp_public
from tests.test_history import OWNER, PLAIN, TECHNICIAN, VIEWER, api  # noqa: F401


def submodel(name, visibility=None, **elements):
    data = {"idShort": name, "submodelElements": elements}
    return data | ({"visibility": visibility} if visibility else {})


async def publish(api, submodels=None):
    response = await api(OWNER, "POST", "/dpp/json/", json={
        "title": "Pump", "product_id": "pump-1",
        "submodels": submodels or [submodel("Open", a="open-value"),
                                   submodel("Trade", "professional", b="trade-value"),
                                   submodel("Secret", "private", c="secret-value")],
    })
    assert response.status_code == 200, response.text
    url = f"/dpp/json/{response.json()['id']}"
    await api(OWNER, "PUT", f"{url}/publish")
    return url


@pytest.mark.parametrize("user,names,hidden", [
    (OWNER, ["Open", "Trade", "Secret"], 0),
    (TECHNICIAN, ["Open", "Trade"], 1),
    (PLAIN, ["Open"], 2),
])
async def test_each_reader_gets_their_part(api, user, names, hidden):
    url = await publish(api)
    response = await api(user, "GET", url)
    body = response.json()
    assert [sm["idShort"] for sm in body["submodels"]] == names
    assert [sm["idShort"] for sm in body["dpp_data"]["submodels"]] == names
    assert body["hidden_sections"] == hidden
    for name, value in [("Trade", "trade-value"), ("Secret", "secret-value")]:
        export = await api(user, "GET", url.replace("json", "export"))
        assert (value in response.text) == (name in names)
        assert (value in export.text) == (name in names)


async def test_the_public_page_gets_only_public_submodels(api):
    url = await publish(api)
    token = (await api(OWNER, "POST", f"{url}/public-link")).json()["token"]
    response = await api(None, "GET", f"/dpp/public/{token}")
    assert [sm["idShort"] for sm in response.json()["submodels"]] == ["Open"]
    assert response.json()["hidden_sections"] == 2
    assert "trade-value" not in response.text and "secret-value" not in response.text


async def test_an_update_that_omits_visibility_keeps_it(api):
    url = await publish(api)
    await api(OWNER, "PUT", url, json={"submodels": [submodel("Secret", c="new-value")]})
    assert (await api(OWNER, "GET", url)).json()["submodels"][0]["visibility"] == "private"


async def test_unknown_visibility_is_refused(api):
    response = await api(OWNER, "POST", "/dpp/json/", json={
        "title": "x", "product_id": "x-001", "submodels": [submodel("A", "friends")]})
    assert response.status_code == 422


async def test_imported_files_follow_the_submodel_that_shows_them(api, tmp_path, monkeypatch):
    monkeypatch.setattr(dpp_file, "STATIC_DIR", tmp_path)
    monkeypatch.setattr(dpp_public, "STATIC_DIR", tmp_path)
    url = await publish(api)
    (tmp_path / "pump-1").mkdir()
    for name in ("open.png", "secret.png", "source.xml"):
        (tmp_path / "pump-1" / name).write_bytes(b"data")
    await api(OWNER, "PUT", url, json={"submodels": [
        submodel("Open", photo="/dpp/files/static/pump-1/open.png"),
        submodel("Secret", "private", photo="/dpp/files/static/pump-1/secret.png")]})

    async def fetch(user, name):
        return (await api(user, "GET", f"/dpp/files/static/pump-1/{name}")).status_code

    assert [await fetch(VIEWER, n) for n in ("open.png", "secret.png", "source.xml")] == [200, 404, 404]
    assert [await fetch(OWNER, n) for n in ("open.png", "secret.png", "source.xml")] == [200, 200, 200]
