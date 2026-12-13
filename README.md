# DPP Platform

![tests](https://github.com/zoeleve/dpp-platform/actions/workflows/tests.yml/badge.svg)

A platform for **Digital Product Passports (DPP)**: structured records that follow a product
through its life, from manufacturing to recycling, based on the
Asset Administration Shell (AAS) data model.

- Create and edit passports, or import them from `.aasx` files
- Search, publish and export them as JSON or PDF
- Trace each product: change history and lifecycle events such as repair or recycling
- Link a product to the passports of its components and follow its journey as a diagram
- Anyone can read a published passport without an account, from its QR code or product ID; signing in shows more
- Decide per submodel and per document who sees it: everyone, professionals, or only the owner
- Attach declarations of conformity, manuals and certificates (PDF, PNG, JPEG)
- Start from a product category template and see which fields are still empty
- Explore each passport as an RDF graph and query published ones with SPARQL
- Manage users and roles, in English or Greek

> **This repository does not run as it is.** A few core modules are proprietary and left out
> (see [Run](#run)). The screenshots below show the complete platform.

## Screenshots

All data shown is fictional.

**Traceability:** the components a product is made from, and its journey.

![Traceability tab of a pump: motor, casing and seal, then the journey steps](docs/screenshots/traceability.jpg)

**Semantic graph** of a passport, built from its RDF.

![Graph with the passport, its manufacturer, submodel and values](docs/screenshots/graph.jpg)

**Dashboard** with search and status.

![Dashboard listing four passports](docs/screenshots/dashboard.jpg)

**Public page** opened from the QR code, on a phone, without login.

<img src="docs/screenshots/public-mobile.jpg" alt="Public passport on a phone showing components and journey" width="300">

## Who sees what

A draft is seen by its owner and admins. Publishing makes the passport readable by
**anyone, without logging in**: through the link in its QR code, or by entering its
exact product ID on the front page. The front page also lists, and searches by name,
the passports whose owner chose **Show in the public list**; the others are not
browsable. Each submodel and document has its own audience:

| Visibility | Who |
|---|---|
| Everyone | anyone, with or without an account |
| Professionals | users whose sub-role is manufacturer, technician, distributor, recycler, inspector, auditor or partner (an admin assigns it) |
| Only me and admins | the owner and admins |

This applies to the passport, the JSON and PDF exports, files from imported AASX
packages, documents, the graph and search. Only public submodels are written to
Fuseki, so SPARQL queries never reach the rest. The public page shows lifecycle
events with their type, date and location; their notes stay behind the login.

The category templates (battery, electronics, textile) are examples to adapt. They
are not the legal requirements of any regulation.

## Architecture

```mermaid
flowchart LR
    B[Browser] --> N[nginx gateway]
    N -->|pages| F[frontend<br/>React]
    N -->|/auth, /users| A[auth]
    N -->|/dpp| P[passport]
    N -->|/dpp/sparql| S[semantic]

    A --> ADB[(PostgreSQL<br/>auth)]
    P --> PDB[(PostgreSQL<br/>dpp)]
    P -->|events| R[(Redis)]
    R --> S
    S --> FU[(Fuseki<br/>RDF)]
```

| Service | Responsibility | Data it owns |
|---|---|---|
| [`services/auth`](services/auth/README.md) | Users, login, roles | `auth` database, private signing key |
| [`services/passport`](services/passport/README.md) | Passports, AASX import, export | `dpp` database, uploaded files |
| [`services/semantic`](services/semantic/README.md) | RDF graphs and SPARQL | Its own copy in Redis, Fuseki |

**How they stay independent**

- No service reads another service's database.
- `auth` signs tokens (RS256). The others only hold the public key and verify them.
- `passport` publishes `dpp.upserted` and `dpp.deleted` to the Redis stream `dpp.events`.
  `semantic` builds its own copy from them.
- Only published passports are written to Fuseki, so SPARQL queries never see drafts.

Prometheus, Grafana, Loki and Promtail cover metrics and logs. The services run on one
PostgreSQL server in development, in separate databases.

## Repository layout

| Path | Contents |
|---|---|
| `frontend/` | React app ([README](frontend/README.md)) |
| `services/` | The three backend services |
| `gateway/` | nginx reverse proxy |
| `monitoring/` | Prometheus, Promtail and Loki configuration |
| `libs/common/` | Placeholder for shared technical code |

## Run

Requires Docker.

> Some modules are kept out of git as proprietary, so a fresh clone does not start without them:
> `dpp_search_engine.py` and `generic_extractor.py` in `services/passport/app/utils/`,
> and `services/semantic/app/rdf_converter.py`.

1. Copy `services/passport/.env.example` to `services/passport/.env` and fill it in.
2. Build the images and create the token signing keys (once):

   ```powershell
   docker compose build
   docker compose run --rm --no-deps -v "${PWD}/services/auth/keys:/out" auth python scripts/generate_jwt_keys.py /out
   ```

3. `docker compose up`
4. Make the first admin (there is no open sign up), then log in at http://localhost:

   ```powershell
   docker compose exec auth python -m scripts.create_admin admin admin@example.com
   ```

   The admin creates the other accounts. To let anyone create a read-only account,
   set `ALLOW_PUBLIC_SIGNUP=true` in a `.env` file next to `docker-compose.yaml`.

A QR code holds the address you opened the app with, so one made on `http://localhost`
works only on this computer. To scan it from a phone, put your computer's network address
in a `.env` file next to `docker-compose.yaml` before creating the code, and run
`docker compose up -d` again:

```
PUBLIC_BASE_URL=http://192.168.1.10
```

| | URL |
|---|---|
| Application | http://localhost |
| API docs: passport | http://localhost/docs |
| API docs: auth, semantic | http://localhost:8002/docs, http://localhost:8001/docs |
| Grafana, Prometheus, Fuseki | http://localhost:3001, :9090, :3030 |

The defaults (database, Fuseki and Grafana passwords, open ports, no HTTPS) are for local
development only.

## Tests

```powershell
docker compose exec auth pytest
docker compose exec passport pytest
docker compose exec semantic pytest
```

GitHub Actions runs them on every push. There the proprietary modules are replaced by
stand-ins, and the few tests that need the real ones are skipped.

## Maintenance

Resend every passport to `semantic`, for example after Redis was down:

```powershell
docker compose exec passport python -m scripts.publish_all_dpps
```

An event that fails to publish is only logged. This command cannot resend a delete.

Coming from the earlier version with a single database, copy the users once:

```powershell
docker compose exec auth python -m scripts.migrate_users
```
