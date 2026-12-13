# passport service

The core of the platform: Digital Product Passports, AASX import, search and export.
FastAPI with PostgreSQL (passport data as JSONB).

Accounts and login belong to [`auth`](../auth/README.md), graphs and SPARQL to
[`semantic`](../semantic/README.md). See the [root README](../../README.md) to run the platform.

## API

Every request needs a `Bearer` token issued by `auth`.

| Method | Path | Description |
|---|---|---|
| `POST` | `/dpp/json/` | Create a passport |
| `GET` `PUT` `DELETE` | `/dpp/json/{id}` | Read, update, delete |
| `PUT` | `/dpp/json/{id}/publish`, `/unpublish` | Change visibility |
| `POST` | `/dpp/json/search` | Simple or advanced search |
| `GET` | `/dpp/json/stats` | Counts |
| `POST` | `/dpp/files/upload` | Import an `.aasx` or `.zip` file |
| `GET` | `/dpp/files/static/{uuid}/{path}` | Images and documents from an import |
| `GET` | `/dpp/export/{id}`, `/{id}/pdf` | Export as JSON or PDF |
| `GET` | `/system/health`, `/logs`, `/config` | Admin only; through nginx under `/api/system/` |

Swagger: http://localhost/docs

## Access

Admins see and change everything. Others see published passports and their own, and change
only their own. The frontend hides creating and uploading from viewers, but this service
does not enforce that yet.

## Events

After each change it publishes to the Redis stream `dpp.events`
(`app/events/publisher.py`).

## Layout

```
app/
├── configs/   settings and roles
├── db/        database engine and session
├── events/    publishing to Redis
├── models/    DPP table, and the identity read from a token
├── routers/   API routes
├── schemas/   Pydantic schemas
└── utils/     token verification, access rules, logging
```

## Tests

`docker compose exec passport pytest`

The end-to-end test uses the database of the running stack.
