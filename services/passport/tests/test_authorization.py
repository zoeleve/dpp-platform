"""
Access control for DPP export and static files: admins see everything,
others only published DPPs or their own.

Runs without PostgreSQL: real queries against in-memory SQLite, with the
current user injected instead of logging in.
"""
import pytest
from httpx import AsyncClient
from sqlalchemy import create_engine
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.ext.compiler import compiles
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.configs.roles import Role
from app.db.database_postgre import Base, get_db
from app.main import app
from app.models.dpp import DPP
from app.models.user import User
from app.routers import dpp_file
from app.utils.jwt_handler import get_current_active_user


@compiles(JSONB, "sqlite")
def _jsonb_on_sqlite(element, compiler, **kw):
    return "JSON"


USERS = {
    "owner": User(id=1, username="owner", role=Role.USER),
    "other": User(id=2, username="other", role=Role.USER),
    "admin": User(id=3, username="admin", role=Role.ADMIN),
}

DRAFT, PUBLISHED, MANUAL, ORPHAN = "draft-uuid", "published-uuid", "manual-uuid", "orphan-uuid"


class AsyncSessionAdapter:
    """The parts of AsyncSession the routers use, over a sync session."""

    def __init__(self, session: Session):
        self.session = session

    async def get(self, *args):
        return self.session.get(*args)

    async def execute(self, statement):
        return self.session.execute(statement)

    def add(self, obj):
        self.session.add(obj)

    async def commit(self):
        self.session.commit()

    async def refresh(self, obj):
        self.session.refresh(obj)


@pytest.fixture
def dpps(tmp_path, monkeypatch):
    """A draft and a published DPP with files, a DPP without files, an orphaned folder."""
    static_dir = tmp_path / "static"
    for name in (DRAFT, PUBLISHED, ORPHAN):
        (static_dir / name).mkdir(parents=True)
        (static_dir / name / "doc.txt").write_text(name)
    (tmp_path / "secret.txt").write_text("outside")
    monkeypatch.setattr(dpp_file, "STATIC_DIR", static_dir)

    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        rows = {
            name: DPP(
                dpp_uuid=name,
                title=name,
                owner_id=USERS["owner"].id,
                is_published=name == PUBLISHED,
                # others get only the files a passport refers to
                dpp_data={"manufacturer": "Acme", "manual": f"/dpp/files/static/{name}/doc.txt"},
            )
            for name in (DRAFT, PUBLISHED, MANUAL)
        }
        session.add_all(rows.values())
        session.commit()
        ids = {name: row.id for name, row in rows.items()}

        app.dependency_overrides[get_db] = lambda: AsyncSessionAdapter(session)
        yield ids
        app.dependency_overrides.clear()
    engine.dispose()


def login_as(who: str):
    app.dependency_overrides[get_current_active_user] = lambda: USERS[who]


ACCESS = [
    ("owner", DRAFT, 200),
    ("other", DRAFT, 403),
    ("admin", DRAFT, 200),
    ("owner", PUBLISHED, 200),
    ("other", PUBLISHED, 200),
    ("admin", PUBLISHED, 200),
]


@pytest.mark.parametrize("who,name,expected", ACCESS)
@pytest.mark.parametrize(
    "url",
    ["/dpp/export/{id}", "/dpp/export/{id}/pdf", "/dpp/files/static/{name}/doc.txt", "/dpp/json/{id}"],
)
async def test_access_rule(client: AsyncClient, dpps, url, who, name, expected):
    login_as(who)
    response = await client.get(url.format(id=dpps[name], name=name))
    assert response.status_code == expected, response.text


@pytest.mark.parametrize("who,expected", [("owner", 404), ("other", 404), ("admin", 200)])
async def test_folder_without_dpp_is_admin_only(client: AsyncClient, dpps, who, expected):
    login_as(who)
    response = await client.get(f"/dpp/files/static/{ORPHAN}/doc.txt")
    assert response.status_code == expected


@pytest.mark.parametrize(
    "path",
    [
        # Authorized for the published DPP, but reaching into the draft's folder
        f"{PUBLISHED}/%2E%2E/{DRAFT}/doc.txt",
        f"{PUBLISHED}/..%2F{DRAFT}%2Fdoc.txt",
        f"%2E%2E/{PUBLISHED}/doc.txt",
        # Leaving the static directory
        f"{PUBLISHED}/..%2F..%2Fsecret.txt",
    ],
)
async def test_path_traversal_is_rejected(client: AsyncClient, dpps, path):
    login_as("other")
    response = await client.get(f"/dpp/files/static/{path}")
    assert response.status_code == 400, response.text


@pytest.mark.parametrize("alias", [DRAFT.upper(), DRAFT + "."])
async def test_folder_aliases_do_not_bypass_the_check(client: AsyncClient, dpps, alias):
    """Windows and macOS can resolve these to the draft's folder."""
    login_as("other")
    response = await client.get(f"/dpp/files/static/{alias}/doc.txt")
    assert response.status_code in (400, 404), response.text


async def test_new_dpp_cannot_claim_leftover_folder(client: AsyncClient, dpps):
    login_as("other")
    response = await client.post("/dpp/json/", json={"title": "x", "product_id": ORPHAN})
    assert response.status_code == 400, response.text


async def test_rename_cannot_claim_leftover_folder(client: AsyncClient, dpps):
    login_as("owner")
    response = await client.put(f"/dpp/json/{dpps[MANUAL]}", json={"product_id": ORPHAN})
    assert response.status_code == 400, response.text


async def test_dpp_with_files_keeps_its_uuid(client: AsyncClient, dpps):
    login_as("owner")
    url = f"/dpp/json/{dpps[DRAFT]}"
    renamed = await client.put(url, json={"product_id": "new-product-id"})
    assert renamed.status_code == 400, renamed.text

    unchanged = await client.put(url, json={"product_id": DRAFT, "title": "Renamed"})
    assert unchanged.status_code == 200, unchanged.text

    files = await client.get(f"/dpp/files/static/{DRAFT}/doc.txt")
    assert files.status_code == 200


async def test_dpp_without_files_can_be_renamed(client: AsyncClient, dpps):
    login_as("owner")
    response = await client.put(f"/dpp/json/{dpps[MANUAL]}", json={"product_id": "new-product-id"})
    assert response.status_code == 200, response.text
    assert response.json()["dpp_uuid"] == "new-product-id"
