"""Inactive users are refused everywhere, and /system/config only reads real settings."""
import pytest
from fastapi import HTTPException

from app.configs.config import settings
from app.routers.system import get_system_config
from app.utils.auth import get_current_user
from app.utils.jwt_handler import get_current_active_user
from tests.test_tokens import bearer, db, keys  # noqa: F401  (fixtures)


@pytest.mark.parametrize("dependency", [get_current_user, get_current_active_user])
async def test_refuses_inactive_user(dependency, db):  # noqa: F811
    from app.models.user import User

    db.session.get(User, 1).is_active = False
    db.session.commit()
    with pytest.raises(HTTPException) as error:
        await dependency(bearer(), db)
    assert error.value.status_code == 400


async def test_system_config_has_no_secrets():
    config = await get_system_config(current_user=None)
    assert config["app_name"] == settings.app_name
    assert config["jwt"]["algorithm"] == "RS256"
    assert settings.POSTGRES_PASSWORD not in config["database"].values()
