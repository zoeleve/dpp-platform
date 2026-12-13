# DPP Platform

Digital Product Passport platform, moving step by step to microservices.

| Path | Contents |
|---|---|
| `frontend/` | React app |
| `services/passport/` | FastAPI: DPPs, files, export |
| `services/auth/` | FastAPI: users, login, roles |
| `services/semantic/` | FastAPI: RDF graphs and SPARQL |
| `libs/common/` | planned shared code |
| `gateway/` | nginx reverse proxy |
| `monitoring/` | Prometheus, Promtail, Loki config |

## Run

1. Copy `services/passport/.env.example` to `services/passport/.env` and fill it in.
2. Build the images and create the token signing keys (once):

   ```powershell
   docker compose build
   docker compose run --rm --no-deps -v "${PWD}/services/auth/keys:/out" auth python scripts/generate_jwt_keys.py /out
   ```

3. `docker compose up`
4. Open http://localhost

Docker uses its own local PostgreSQL, whatever database `.env` points to.
It starts empty. Sign up in the app, then make the first admin with:

```
docker compose exec postgres psql -U dpp -d auth -c "UPDATE users SET role='ADMIN' WHERE username='<your username>';"
```

## Migration steps

1. Monorepo layout, no behaviour change
2. RS256 tokens with `user_id`
3. Split out `semantic`
4. Split out `auth`

## Databases

auth owns the `auth` database, passport owns `dpp`; both on the local PostgreSQL.
Coming from the version with a single database, copy the users once:

```powershell
docker compose exec auth python -m scripts.migrate_users
```

## Events

passport publishes `dpp.upserted` and `dpp.deleted` to the Redis stream `dpp.events`.
semantic keeps its own copy from them and writes only published DPPs to Fuseki.

To fill or repair semantic (first run, or after Redis was down):

```powershell
docker compose exec passport python -m scripts.publish_all_dpps
```

Known limit: an event that fails to publish is only logged. The command above
resends existing DPPs, but cannot resend a delete.

Some modules are listed in a service's `.gitignore` as proprietary
(`services/passport/app/utils/`, `services/semantic/app/rdf_converter.py`).
A fresh clone needs them added separately.
