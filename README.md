# DPP Platform

Digital Product Passport platform, moving step by step to microservices.

| Path | Contents |
|---|---|
| `frontend/` | React app |
| `services/passport/` | FastAPI backend (still includes auth and semantic code) |
| `services/auth/` | planned |
| `services/semantic/` | planned |
| `libs/common/` | planned shared code |
| `gateway/` | nginx reverse proxy |
| `monitoring/` | Prometheus, Promtail, Loki config |

## Run

1. Copy `services/passport/.env.example` to `services/passport/.env` and fill it in.
2. Build the images and create the token signing keys (once):

   ```powershell
   docker compose build
   docker compose run --rm --no-deps -v "${PWD}/services/passport/keys:/out" backend python scripts/generate_jwt_keys.py /out
   ```

3. `docker compose up`
4. Open http://localhost

Docker uses its own local PostgreSQL, whatever database `.env` points to.
It starts empty. Sign up in the app, then make the first admin with:

```
docker compose exec postgres psql -U dpp -d dpp -c "UPDATE users SET role='ADMIN' WHERE username='<your username>';"
```

## Migration steps

1. Monorepo layout, no behaviour change
2. RS256 tokens with `user_id`
3. Split out `semantic`
4. Split out `auth`

Some modules under `services/passport/app/utils/` are listed in that service's
`.gitignore` as proprietary. A fresh clone needs them added separately.
