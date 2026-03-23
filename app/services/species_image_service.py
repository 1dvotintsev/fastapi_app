"""Generate and cache species illustration images via DALL-E 3."""
import base64
import logging

from sqlalchemy.ext.asyncio import AsyncSession

from app.integrations.openai_client import get_openai_client
from app.integrations.s3_client import upload_photo
from app.models.plant_species import PlantSpecies

logger = logging.getLogger(__name__)


async def ensure_species_image(db: AsyncSession, species: PlantSpecies) -> str | None:
    """Generate a DALL-E 3 image for the species if one does not exist yet.

    Returns the image URL, or None if generation failed.
    """
    if species.image_url:
        return species.image_url

    try:
        client = get_openai_client()
        response = await client.images.generate(
            model="dall-e-3",
            prompt=(
                f"Красивая иллюстрация комнатного растения {species.common_name} "
                f"({species.scientific_name}) в горшке на светлом фоне. "
                "Ботаническая иллюстрация, детализированный реалистичный стиль, мягкое освещение."
            ),
            size="1024x1024",
            quality="standard",
            n=1,
            response_format="b64_json",
        )

        image_data = base64.b64decode(response.data[0].b64_json)
        url, _ = await upload_photo(image_data, content_type="image/png")

        species.image_url = url
        db.add(species)
        await db.commit()

        logger.info("Generated image for %s: %s", species.common_name, url)
        return url

    except Exception as exc:
        logger.error("Failed to generate image for %s: %s", species.common_name, exc)
        return None
