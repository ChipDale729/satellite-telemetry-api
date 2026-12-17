from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # file-backed so data survives restarts
    database_url: str = "sqlite:///./telemetry.db"
    # JSON list, e.g. CORS_ORIGINS='["https://my-app.vercel.app"]'
    cors_origins: list[str] = ["http://localhost:5173"]


settings = Settings()
