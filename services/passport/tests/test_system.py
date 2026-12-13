from app.configs.config import settings
from app.routers.system import get_system_config


async def test_system_config_has_no_secrets():
    config = await get_system_config(current_user=None)
    assert config["app_name"] == settings.app_name
    assert config["jwt"]["algorithm"] == "RS256"
    assert settings.POSTGRES_PASSWORD not in config["database"].values()
