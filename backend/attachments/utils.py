from django.conf import settings
from minio import Minio


def get_minio_client():
    return Minio(
        settings.MINIO_ENDPOINT,
        access_key=settings.MINIO_ACCESS_KEY,
        secret_key=settings.MINIO_SECRET_KEY,
        secure=settings.MINIO_USE_HTTPS,
    )


def ensure_bucket_exists():
    client = get_minio_client()
    if not client.bucket_exists(settings.MINIO_BUCKET):
        client.make_bucket(settings.MINIO_BUCKET)


def generate_presigned_url(object_name, expires=3600):
    client = get_minio_client()
    return client.presigned_get_object(
        settings.MINIO_BUCKET,
        object_name,
        expires=expires,
    )


def upload_file_object(object_name, file_data, length, content_type='application/octet-stream'):
    client = get_minio_client()
    ensure_bucket_exists()
    client.put_object(
        settings.MINIO_BUCKET,
        object_name,
        file_data,
        length,
        content_type=content_type,
    )
