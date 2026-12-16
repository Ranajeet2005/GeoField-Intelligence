from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "GeoField Intelligence"
    app_version: str = "1.0.0"
    api_prefix: str = "/api/v1"

    database_url: str = (
        "postgresql+psycopg://geofield_user:"
        "ChangeThis_StrongPassword_2026@localhost:5432/geofield_db"
    )

    secret_key: str = "change-this-secret-key-before-deployment"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 60

    groq_api_key: str = ""

    cors_origins: list[str] = [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ]

    auto_create_tables: bool = False

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )


settings = Settings()
