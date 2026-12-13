"""The public list holds only what owners put there."""
import pytest

from tests.test_history import OWNER, PLAIN, TECHNICIAN, VIEWER, api  # noqa: F401


async def make(api, product_id, title, listed=True, publish=True):
    response = await api(OWNER, "POST", "/dpp/json/", json={
        "title": title, "product_id": product_id, "manufacturer": "Acme Works",
        "submodels": [{"idShort": "S", "submodelElements": {"a": "hidden-word"}}]})
    url = f"/dpp/json/{response.json()['id']}"
    if publish:
        await api(OWNER, "PUT", f"{url}/publish")
    if listed:
        assert (await api(OWNER, "PUT", f"{url}/catalog", json={"listed": True})).status_code == 200
    return url


async def catalog(api, **params):
    return (await api(None, "GET", "/dpp/public-catalog", params=params)).json()


async def test_only_listed_and_published_passports_appear(api):
    await make(api, "pump-1", "Pump")
    await make(api, "motor-1", "Motor", listed=False)
    await make(api, "seal-1", "Seal", publish=False)
    body = await catalog(api)
    assert body["total"] == 1
    assert [(i["title"], i["product_id"], i["manufacturer"]) for i in body["items"]] == [("Pump", "pump-1", "Acme Works")]
    assert "owner_id" not in str(body)


async def test_unpublishing_and_unlisting_remove_it(api):
    url = await make(api, "pump-1", "Pump")
    await api(OWNER, "PUT", f"{url}/unpublish")
    assert (await catalog(api))["total"] == 0
    await api(OWNER, "PUT", f"{url}/publish")
    assert (await catalog(api))["total"] == 1
    assert (await api(OWNER, "PUT", f"{url}/catalog", json={"listed": False})).json()["listed"] is False
    assert (await catalog(api))["total"] == 0


async def test_search_covers_only_what_the_list_shows(api):
    await make(api, "pump-1", "Water pump")
    await make(api, "motor_1", "Motor")
    for q, titles in [("water", ["Water pump"]), ("acme", ["Motor", "Water pump"]), ("motor_1", ["Motor"]),
                      ("hidden-word", []), ("%", []), ("_", ["Motor"])]:
        assert [i["title"] for i in (await catalog(api, q=q))["items"]] == titles, q


async def test_pages(api):
    for number in range(3):
        await make(api, f"item-{number}", f"Item {number}")
    body = await catalog(api, limit=2, offset=2)
    assert (body["total"], [i["title"] for i in body["items"]]) == (3, ["Item 2"])


@pytest.mark.parametrize("user", [PLAIN, TECHNICIAN, VIEWER])
async def test_only_the_owner_lists(api, user):
    url = await make(api, "pump-1", "Pump", listed=False)
    assert (await api(user, "PUT", f"{url}/catalog", json={"listed": True})).status_code == 403
    assert (await api(user, "GET", f"{url}/public-link")).json()["can_manage"] is False
