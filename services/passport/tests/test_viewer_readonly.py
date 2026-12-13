"""Viewers are read-only. The role check runs before any database access."""
import pytest
from httpx import ASGITransport, AsyncClient

from app.configs.roles import Role
from app.main import app
from app.models.user import User
from app.utils.jwt_handler import get_current_active_user

WRITES = [
    ("POST", "/dpp/json/", {"json": {}}),
    ("PUT", "/dpp/json/1", {"json": {}}),
    ("PUT", "/dpp/json/1/publish", {}),
    ("PUT", "/dpp/json/1/unpublish", {}),
    ("DELETE", "/dpp/json/1", {}),
    ("POST", "/dpp/files/upload", {"files": {"file": ("a.aasx", b"x")}}),
]


@pytest.fixture
def as_viewer():
    app.dependency_overrides[get_current_active_user] = lambda: User(id=1, username="v", role=Role.VIEWER)
    yield
    app.dependency_overrides.clear()


@pytest.mark.parametrize("method,path,body", WRITES)
async def test_viewer_cannot_write(method, path, body, as_viewer):
    # A valid body for create, so that only the role can refuse it
    if method == "POST" and path == "/dpp/json/":
        body = {"json": {"title": "t", "identification": {"productID": "p"}}}
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.request(method, path, **body)
    assert response.status_code == 403, response.text
