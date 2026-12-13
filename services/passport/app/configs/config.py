from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "DPP Management Platform"
    
    # Database settings
    POSTGRES_USER: str
    POSTGRES_PASSWORD: str
    POSTGRES_SERVER: str
    POSTGRES_PORT: str
    POSTGRES_DB: str

    # Security settings
    JWT_PRIVATE_KEY_FILE: str = "keys/jwt_private.pem"
    JWT_PUBLIC_KEY_FILE: str = "keys/jwt_public.pem"
    ACCESS_TOKEN_EXPIRE_MINUTES: int

    # Events for other services
    REDIS_URL: str = "redis://localhost:6379/0"

    LOG_LEVEL: str

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()
