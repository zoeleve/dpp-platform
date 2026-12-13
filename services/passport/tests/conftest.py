import pytest
import pytest_asyncio
from httpx import AsyncClient, ASGITransport
from app.main import app
from app.events import publisher
from app.configs.config import settings
from tests.keys import make_key_pair, make_token

real_publish = publisher._publish


@pytest.fixture(autouse=True)
def published(monkeypatch):
    """Tests never write to the real event stream; they can inspect this list."""
    events = []

    async def record(event_type, data):
        events.append((event_type, data["id"]))

    monkeypatch.setattr(publisher, "_publish", record)
    return events


@pytest_asyncio.fixture
async def client():
    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://testserver",
    ) as ac:
        yield ac

@pytest.fixture
def auth_headers(tmp_path, monkeypatch):
    """A token as auth would issue it, for a user id no real account has."""
    private, public = make_key_pair()
    path = tmp_path / "jwt_public.pem"
    path.write_text(public)
    monkeypatch.setattr(settings, "JWT_PUBLIC_KEY_FILE", str(path))
    token = make_token(private, sub="e2e", user_id=2_000_000_000, role="user")
    return {"Authorization": f"Bearer {token}"}
