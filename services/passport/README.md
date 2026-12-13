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
| `GET` `POST` | `/dpp/json/{id}/events` | History; record a lifecycle event |
| `GET` | `/system/health`, `/logs`, `/config` | Admin only; through nginx under `/api/system/` |

Swagger: http://localhost/docs

## Access

| Role | Can |
|---|---|
| `admin` | See and change everything |
| `user` | See published passports and their own; create, and change their own |
| `viewer` | Only read; every change is refused with 403 |

The role comes from the token, so a role change applies from the next login.

## History

Every passport keeps a history. Creating, editing (field by field), publishing and
unpublishing are recorded by the service. People add lifecycle events: production,
transport, repair, recycling, inspection or a note. Entries are never edited, and are
removed only when the passport itself is deleted.

The owner and admins may record any event. On a published passport, a `user` with a
subrole may record its own kind:

| Subrole | Event |
|---|---|
| manufacturer | production |
| distributor | transport |
| technician | repair |
| recycler | recycling |
| inspector, auditor | inspection |

Only the owner and admins see edits and withdrawals.

## Events

After each change it publishes to the Redis stream `dpp.events`
(`app/events/publisher.py`).

## Layout

```
app/
├── configs/   settings and roles
├── db/        database engine and session
├── events/    publishing to Redis
├── models/    DPP and history tables, and the identity read from a token
├── routers/   API routes
├── schemas/   Pydantic schemas
└── utils/     token verification, access rules, logging
```

## Tests

`docker compose exec passport pytest`

The end-to-end test uses the database of the running stack.
