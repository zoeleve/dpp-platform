"""Attaching documents and who may open them."""
import pytest

from app.utils import documents
from tests.test_history import OWNER, PLAIN, TECHNICIAN, VIEWER, api, create  # noqa: F401

PDF = b"%PDF-1.4 test"


@pytest.fixture(autouse=True)
def store(tmp_path, monkeypatch):
    monkeypatch.setattr(documents, "DOCUMENT_DIR", tmp_path)
    return tmp_path


async def attach(api, url, visibility="public", name="manual.pdf", content=PDF, user=OWNER):
    return await api(user, "POST", f"{url}/documents", files={"file": (name, content)},
                     data={"title": visibility, "kind": "manual", "visibility": visibility})


async def published(api):
    url = await create(api)
    ids = {level: (await attach(api, url, level)).json()["id"]
           for level in ("public", "professional", "private")}
    await api(OWNER, "PUT", f"{url}/publish")
    return url, ids


@pytest.mark.parametrize("user,expected", [
    (OWNER, ["public", "professional", "private"]),
    (TECHNICIAN, ["public", "professional"]),
    (PLAIN, ["public"]),
])
async def test_each_reader_gets_their_documents(api, user, expected):
    url, ids = await published(api)
    listed = (await api(user, "GET", f"{url}/documents")).json()["documents"]
    assert [d["title"] for d in listed] == expected
    for level, document_id in ids.items():
        response = await api(user, "GET", f"{url}/documents/{document_id}/file")
        assert response.status_code == (200 if level in expected else 404)


async def test_public_page_offers_public_documents_only(api):
    url, ids = await published(api)
    token = (await api(OWNER, "POST", f"{url}/public-link")).json()["token"]
    listed = (await api(None, "GET", f"/dpp/public/{token}")).json()["documents"]
    assert [d["title"] for d in listed] == ["public"]
    response = await api(None, "GET", f"/dpp/public/{token}/documents/{ids['public']}")
    assert response.content == PDF
    assert response.headers["x-content-type-options"] == "nosniff"
    for level in ("professional", "private"):
        assert (await api(None, "GET", f"/dpp/public/{token}/documents/{ids[level]}")).status_code == 404


@pytest.mark.parametrize("name,content,code", [
    ("page.html", b"<script>", 400),
    ("fake.pdf", b"<script>", 400),
    ("big.pdf", PDF + b"0" * documents.MAX_SIZE, 413),
])
async def test_refused_files(api, name, content, code):
    url = await create(api)
    assert (await attach(api, url, name=name, content=content)).status_code == code


@pytest.mark.parametrize("user", [PLAIN, TECHNICIAN, VIEWER])
async def test_only_the_owner_attaches(api, user):
    url = await create(api)
    await api(OWNER, "PUT", f"{url}/publish")
    assert (await attach(api, url, user=user)).status_code == 403


async def test_removing_deletes_the_file_and_is_recorded(api, store):
    url = await create(api)
    document_id = (await attach(api, url)).json()["id"]
    assert (await api(OWNER, "DELETE", f"{url}/documents/{document_id}")).status_code == 204
    assert list(store.rglob("*.pdf")) == []
    changes = (await api(OWNER, "GET", f"{url}/events")).json()["events"][0]["changes"]
    assert changes == [{"field": "documents.manual", "old": "public", "new": None}]
