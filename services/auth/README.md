# auth service

Users, login and roles. Owns the `auth` database and the private signing key.

| Path | Description |
|---|---|
| `/auth/login`, `/auth/me` | Login and current user |
| `/users/...` | Sign up and user management |

Swagger: http://localhost:8002/docs

- Signs RS256 tokens with `sub`, `user_id`, `role`, `subrole`. Other services only get the public key.
- Deactivating a user blocks login and `/users` at once. Other services accept the old token until it expires.
- Deleting a user leaves their DPPs in place; an admin can still manage them.

Tests: `docker compose exec auth pytest`
