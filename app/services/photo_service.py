import logging

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.integrations import s3_client
from app.models.photo import Photo

logger = logging.getLogger(__name__)


async def upload_plant_photo(
    db: AsyncSession,
    plant_id: int,
    file_bytes: bytes,
    purpose: str,
) -> Photo:
    """Upload a photo to S3 and save its record in the DB.

    If purpose == 'profile', clears is_primary on all other photos for this plant
    before setting the new one as primary.
    """
    url, s3_key = await s3_client.upload_photo(file_bytes)

    if purpose == "profile":
        result = await db.execute(
            select(Photo).where(
                Photo.plant_id == plant_id,
                Photo.is_primary == True,  # noqa: E712
            )
        )
        for existing in result.scalars().all():
            existing.is_primary = False

    photo = Photo(
        plant_id=plant_id,
        url=url,
        s3_key=s3_key,
        purpose=purpose,
        is_primary=(purpose == "profile"),
    )
    db.add(photo)
    await db.commit()
    await db.refresh(photo)
    logger.info("Saved photo record: plant_id=%s purpose=%s", plant_id, purpose)
    return photo
