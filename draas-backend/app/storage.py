"""
MinIO (S3-compatible) storage client.
Handles uploading and downloading backup files.
"""

import asyncio

from minio import Minio

from app.config import settings


def _get_minio_client() -> Minio:
    return Minio(
        settings.MINIO_ENDPOINT,
        access_key=settings.MINIO_ACCESS_KEY,
        secret_key=settings.MINIO_SECRET_KEY,
        secure=settings.MINIO_SECURE,
    )


def _ensure_bucket_exists(client: Minio):
    if not client.bucket_exists(settings.MINIO_BUCKET):
        client.make_bucket(settings.MINIO_BUCKET)


def _upload_file_sync(source_path: str, object_name: str) -> str:
    client = _get_minio_client()
    _ensure_bucket_exists(client)
    client.fput_object(settings.MINIO_BUCKET, object_name, source_path)
    return object_name


def _download_file_sync(object_name: str, dest_path: str):
    client = _get_minio_client()
    client.fget_object(settings.MINIO_BUCKET, object_name, dest_path)


def _delete_file_sync(object_name: str):
    client = _get_minio_client()
    client.remove_object(settings.MINIO_BUCKET, object_name)


async def upload_file(source_path: str, object_name: str) -> str:
    return await asyncio.to_thread(_upload_file_sync, source_path, object_name)


async def download_file(object_name: str, dest_path: str):
    await asyncio.to_thread(_download_file_sync, object_name, dest_path)


async def delete_file(object_name: str):
    await asyncio.to_thread(_delete_file_sync, object_name)
