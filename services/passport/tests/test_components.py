"""Linking a product to the passports of its parts."""
from tests.test_history import OWNER, PLAIN, VIEWER, api  # noqa: F401


async def make(api, product_id, title=None):
    response = await api(OWNER, "POST", "/dpp/json/", json={"title": title or product_id, "product_id": product_id})
    assert response.status_code == 200, response.text
    return response.json()["id"]


async def link(api, parent, child, role="Motor", user=OWNER):
    return await api(user, "POST", f"/dpp/json/{parent}/components", json={"child_id": child, "role": role})


async def read(api, dpp_id, user=OWNER):
    response = await api(user, "GET", f"/dpp/json/{dpp_id}/components")
    assert response.status_code == 200, response.text
    return response.json()


async def test_link_shows_on_both_ends_with_the_place_of_production(api):
    pump, motor = await make(api, "pump-1"), await make(api, "motor-1", "Motor M1")
    await api(OWNER, "POST", f"/dpp/json/{motor}/events", json={"event_type": "production", "location": "Turin"})
    assert (await link(api, pump, motor)).status_code == 201

    part = (await read(api, pump))["components"][0]
    assert (part["role"], part["title"], part["origin"]) == ("Motor", "Motor M1", "Turin")
    assert [p["dpp_id"] for p in (await read(api, motor))["used_in"]] == [pump]
    history = (await api(OWNER, "GET", f"/dpp/json/{pump}/events")).json()["events"]
    assert history[0]["changes"] == [{"field": "components.Motor", "old": None, "new": "Motor M1"}]


async def test_no_loops_and_no_duplicates(api):
    a, b, c = await make(api, "a-001"), await make(api, "b-001"), await make(api, "c-001")
    await link(api, a, b)
    await link(api, b, c)
    assert (await link(api, a, a)).status_code == 400
    assert (await link(api, c, a)).status_code == 400
    assert (await link(api, a, b)).status_code == 400


async def test_only_the_owner_changes_components(api):
    pump, motor = await make(api, "pump-1"), await make(api, "motor-1")
    await api(OWNER, "PUT", f"/dpp/json/{pump}/publish")
    await api(OWNER, "PUT", f"/dpp/json/{motor}/publish")
    for user in (PLAIN, VIEWER):
        assert (await link(api, pump, motor, user=user)).status_code == 403
        assert (await read(api, pump, user))["can_manage"] is False


async def test_a_draft_part_gives_away_only_its_role(api):
    pump, motor = await make(api, "pump-1"), await make(api, "motor-1", "Secret motor")
    await link(api, pump, motor)
    await api(OWNER, "PUT", f"/dpp/json/{pump}/publish")
    part = (await read(api, pump, PLAIN))["components"][0]
    assert part["role"] == "Motor"
    assert part["title"] is None and part["dpp_id"] is None


async def test_public_page_names_only_public_parts(api):
    pump, motor, seal = await make(api, "pump-1"), await make(api, "motor-1", "Motor M1"), await make(api, "seal-1", "Secret seal")
    await link(api, pump, motor)
    await link(api, pump, seal, role="Seal")
    for dpp_id in (pump, motor):  # the seal stays a draft
        await api(OWNER, "PUT", f"/dpp/json/{dpp_id}/publish")
    token = (await api(OWNER, "GET", f"/dpp/json/{pump}/public-link")).json()["token"]
    motor_token = (await api(OWNER, "GET", f"/dpp/json/{motor}/public-link")).json()["token"]

    response = await api(None, "GET", f"/dpp/public/{token}")
    parts = response.json()["components"]
    assert (parts[0]["title"], parts[0]["token"]) == ("Motor M1", motor_token)
    assert parts[1] == {"role": "Seal", "title": None, "manufacturer": None, "origin": None, "token": None}
    assert "Secret seal" not in response.text


async def test_removing_a_component(api):
    pump, motor = await make(api, "pump-1"), await make(api, "motor-1")
    link_id = (await link(api, pump, motor)).json()["link_id"]
    assert (await api(OWNER, "DELETE", f"/dpp/json/{pump}/components/{link_id}")).status_code == 204
    assert (await read(api, pump))["components"] == []
