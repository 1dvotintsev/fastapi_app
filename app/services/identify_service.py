import base64
import logging

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.integrations import openai_client, s3_client
from app.models.photo import Photo
from app.models.plant_species import PlantSpecies
from app.models.user import User
from app.repositories import plant_repo, species_repo
from app.services.care_service import create_initial_schedules

logger = logging.getLogger(__name__)


async def identify_and_save(
    db: AsyncSession, user: User, image_base64: str
) -> dict:
    """Identify a plant from a base64-encoded JPEG and persist everything to DB.

    Steps:
    1. Decode base64 → bytes
    2. Upload photo to S3
    3. Call GPT-4o for species identification
    4. Find or create PlantSpecies by scientific_name
    5. Create Plant (nickname = common_name, photo_url = S3 url)
    6. Create Photo record (purpose='identification', is_primary=True)
    7. Create initial care schedules
    8. Return {plant, species, schedules}
    """
    # 1. Decode
    image_bytes = base64.b64decode(image_base64)

    # 2. Upload to S3
    url, s3_key = await s3_client.upload_photo(image_bytes)
    logger.info("Photo uploaded: %s", s3_key)

    # 3. Identify via GPT-4o
    species_data = await openai_client.identify_plant(image_base64)
    logger.info("Identified as: %s", species_data.get("scientific_name"))

    # 4. Find or create PlantSpecies
    scientific_name = species_data.get("scientific_name")
    species: PlantSpecies | None = None

    if scientific_name:
        result = await db.execute(
            select(PlantSpecies).where(PlantSpecies.scientific_name == scientific_name)
        )
        species = result.scalar_one_or_none()

    if species is None:
        # Build care_tips as dict (GPT sometimes returns a string)
        care_tips_raw = species_data.get("care_tips", {})
        care_tips: dict = (
            {"tips": care_tips_raw} if isinstance(care_tips_raw, str) else (care_tips_raw or {})
        )

        species = await species_repo.create_or_update(
            db,
            {
                "common_name": species_data.get("common_name", "Unknown"),
                "scientific_name": scientific_name,
                "family": species_data.get("family"),
                "water_interval_days": int(species_data.get("water_interval_days", 7)),
                "fertilize_interval_days": int(species_data.get("fertilize_interval_days", 30)),
                "repot_interval_months": int(species_data.get("repot_interval_months", 12)),
                "light_requirement": species_data.get("light_requirement"),
                "temperature_min": species_data.get("temperature_min"),
                "temperature_max": species_data.get("temperature_max"),
                "description": species_data.get("description"),
                "care_tips": care_tips,
            },
        )

    # 5. Create Plant
    plant = await plant_repo.create(
        db,
        user.id,
        {
            "species_id": species.id,
            "nickname": species.common_name,
            "photo_url": url,
        },
    )

    # 6. Create Photo record
    photo = Photo(
        plant_id=plant.id,
        url=url,
        s3_key=s3_key,
        purpose="identification",
        is_primary=True,
    )
    db.add(photo)
    await db.commit()

    # 7. Create initial care schedules
    schedules = await create_initial_schedules(db, plant.id, species, user.location)

    # 8. Re-fetch plant with all relationships
    full_plant = await plant_repo.get_by_id(db, plant.id)
    assert full_plant is not None

    return {
        "plant": full_plant,
        "species": species,
        "schedules": schedules,
    }
