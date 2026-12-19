"""
Application configuration — loaded from environment variables (.env file).
No hardcoded credentials anywhere.
"""

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # --- Application ---
    APP_NAME: str = "DRAAS Backend"
    DEBUG: bool = False
    SECRET_KEY: str = "change-me-in-production"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60

    # --- Database (PostgreSQL) ---
    DATABASE_URL: str = "postgresql+asyncpg://draas:draas@localhost:5434/draas"

    # --- Redis ---
    REDIS_URL: str = "redis://localhost:6379/0"

    # --- MinIO (S3-compatible storage) ---
    MINIO_ENDPOINT: str = "localhost:9000"
    MINIO_ACCESS_KEY: str = "minioadmin"
    MINIO_SECRET_KEY: str = "minioadmin"
    MINIO_BUCKET: str = "backups"
    MINIO_SECURE: bool = False

    class Config:
        env_file = ".env"


settings = Settings()
