from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "DPP Auth Service"

    # Its own database: no other service reads it
    POSTGRES_USER: str
    POSTGRES_PASSWORD: str
    POSTGRES_SERVER: str = "localhost"
    POSTGRES_PORT: str = "5432"
    POSTGRES_DB: str = "auth"

    # The only service that holds the private key
    JWT_PRIVATE_KEY_FILE: str = "keys/jwt_private.pem"
    JWT_PUBLIC_KEY_FILE: str = "keys/jwt_public.pem"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30

    # Off: reading a public passport needs no account, and admins create the rest.
    # On: anyone can make a read-only account.
    ALLOW_PUBLIC_SIGNUP: bool = False

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()
