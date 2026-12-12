# auth service

Not split out yet. The code still lives in `services/passport`.

Will own: users, login, roles, the `users` table.
Routes: `/auth`, `/users`.

Moves here: `app/routers/auth.py`, `app/routers/user.py`, `app/models/user.py`,
`app/schemas/user.py`, `app/utils/security.py`, token creation from `app/utils/jwt_handler.py`.

Needed first: RS256 tokens that carry `user_id`.
