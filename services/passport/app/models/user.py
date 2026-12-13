from dataclasses import dataclass

from app.configs.roles import Role


@dataclass(frozen=True)
class User:
    """Who is calling, as stated by their token. Accounts live in the auth service."""
    id: int
    username: str
    role: Role
