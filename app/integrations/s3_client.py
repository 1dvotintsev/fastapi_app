import asyncio
import logging
from functools import partial
from uuid import uuid4

import boto3

from app.config import settings

logger = logging.getLogger(__name__)

_s3 = None


def _get_client():
    global _s3
    if _s3 is None:
        _s3 = boto3.client(
            "s3",
            endpoint_url=settings.S3_ENDPOINT_URL,
            aws_access_key_id=settings.S3_ACCESS_KEY,
            aws_secret_access_key=settings.S3_SECRET_KEY,
            region_name=settings.S3_REGION,
        )
    return _s3


async def upload_photo(
    file_bytes: bytes, content_type: str = "image/jpeg"
) -> tuple[str, str]:
    """Upload bytes to S3; returns (public_url, s3_key).

    boto3 is synchronous — runs in a thread pool to avoid blocking the event loop.
    """
    s3_key = f"photos/{uuid4()}.jpg"
    client = _get_client()
    loop = asyncio.get_running_loop()
    await loop.run_in_executor(
        None,
        partial(
            client.put_object,
            Bucket=settings.S3_BUCKET_NAME,
            Key=s3_key,
            Body=file_bytes,
            ContentType=content_type,
        ),
    )
    url = f"{settings.S3_ENDPOINT_URL}/{settings.S3_BUCKET_NAME}/{s3_key}"
    logger.info("Uploaded photo to S3: %s", s3_key)
    return url, s3_key


async def delete_photo(s3_key: str) -> None:
    """Delete an object from S3 by key."""
    client = _get_client()
    loop = asyncio.get_running_loop()
    await loop.run_in_executor(
        None,
        partial(
            client.delete_object,
            Bucket=settings.S3_BUCKET_NAME,
            Key=s3_key,
        ),
    )
    logger.info("Deleted photo from S3: %s", s3_key)
