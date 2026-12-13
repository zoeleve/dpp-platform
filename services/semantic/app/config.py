from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "DPP Semantic Service"
    JWT_PUBLIC_KEY_FILE: str = "keys/jwt_public.pem"
    REDIS_URL: str = "redis://localhost:6379/0"
    FUSEKI_HOST: str = "localhost"
    FUSEKI_PORT: int = 3030
    FUSEKI_DATASET_NAME: str = "dpp_dataset"
    FUSEKI_USER: str = "admin"
    FUSEKI_PASSWORD: str = "admin"

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()
