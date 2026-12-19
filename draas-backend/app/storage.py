"""
MinIO (S3-compatible) storage client.
Handles uploading and downloading backup files.
"""

from minio import Minio
from minio.error import S3Error

from app.config import settings


def get_minio_client() -> Minio:
    return Minio(
        settings.MINIO_ENDPOINT,
        access_key=settings.MINIO_ACCESS_KEY,
        secret_key=settings.MINIO_SECRET_KEY,
        secure=settings.MINIO_SECURE,
    )


def ensure_bucket_exists(client: Minio | None = None):
    """Create the backups bucket if it does not exist yet."""
    if client is None:
        client = get_minio_client()
    if not client.bucket_exists(settings.MINIO_BUCKET):
        client.make_bucket(settings.MINIO_BUCKET)


def upload_file(source_path: str, object_name: str) -> str:
    """Upload a file to MinIO. Returns the object name (storage path)."""
    client = get_minio_client()
    ensure_bucket_exists(client)
    client.fput_object(settings.MINIO_BUCKET, object_name, source_path)
    return object_name


def download_file(object_name: str, dest_path: str):
    """Download a file from MinIO to a local path."""
    client = get_minio_client()
    client.fget_object(settings.MINIO_BUCKET, object_name, dest_path)


def delete_file(object_name: str):
    """Remove a file from MinIO."""
    client = get_minio_client()
    client.remove_object(settings.MINIO_BUCKET, object_name)
