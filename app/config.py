from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # in-memory SQLite by default; override with DATABASE_URL to persist to disk
    database_url: str = "sqlite://"
    # JSON list, e.g. CORS_ORIGINS='["https://my-app.vercel.app"]'
    cors_origins: list[str] = ["http://localhost:5173"]
    # fill an empty database with demo readings at startup
    seed_demo_data: bool = True


settings = Settings()
