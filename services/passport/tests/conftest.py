import importlib.util
import sys
import types

import pytest
import pytest_asyncio
from httpx import AsyncClient, ASGITransport


def _stand_in(name, function):
    """Proprietary modules are not in git. Without them the rest is still tested."""
    if name not in sys.modules and importlib.util.find_spec(name) is None:
        module = types.ModuleType(name)
        setattr(module, function, _unavailable)
        module.STAND_IN = True
        sys.modules[name] = module


def _unavailable(*args, **kwargs):
    raise NotImplementedError("Proprietary module, not part of this repository")


_stand_in("app.utils.dpp_search_engine", "search_dpps")
_stand_in("app.utils.generic_extractor", "auto_extract_fields")

from app.main import app
from app.events import publisher
from app.configs.config import settings
from app.db.database_postgre import engine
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
async def running_database():
    """For tests against the database of a running stack; a lone run, as on GitHub, has none."""
    try:
        async with engine.connect():
            pass
    except OSError:
        pytest.skip("needs the database of a running stack")
    yield
    await engine.dispose()  # each test has its own event loop: do not reuse connections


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
