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
2. `docker compose up --build`
3. Open http://localhost

## Migration steps

1. Monorepo layout, no behaviour change
2. RS256 tokens with `user_id`
3. Split out `semantic`
4. Split out `auth`

Some modules under `services/passport/app/utils/` are listed in that service's
`.gitignore` as proprietary. A fresh clone needs them added separately.
