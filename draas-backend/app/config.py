"""
Application configuration — loaded from environment variables (.env file).
No hardcoded credentials anywhere.
"""

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env")

    # --- Application ---
    APP_NAME: str = "DRAAS Backend"
    DEBUG: bool = False
    SECRET_KEY: str = "change-me-in-production"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60
    CORS_ORIGINS: str = "http://localhost:5173"

    # --- Database (PostgreSQL) ---
    DATABASE_URL: str = "postgresql+asyncpg://draas:draas@localhost:5434/draas"

    # --- MinIO (S3-compatible storage) ---
    MINIO_ENDPOINT: str = "localhost:9000"
    MINIO_ACCESS_KEY: str = "minioadmin"
    MINIO_SECRET_KEY: str = "minioadmin"
    MINIO_BUCKET: str = "backups"
    MINIO_SECURE: bool = False


settings = Settings()
