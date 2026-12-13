from dataclasses import dataclass
from typing import Optional

from app.configs.roles import Role


@dataclass(frozen=True)
class User:
    """Who is calling, as stated by their token. Accounts live in the auth service."""
    id: int
    username: str
    role: Role
    subrole: Optional[str] = None
