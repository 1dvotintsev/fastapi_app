import asyncio
import logging
from datetime import datetime

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlalchemy.ext.asyncio import AsyncSession

from app.dependencies import get_current_user, get_db
from app.models.plant import Plant
from app.models.user import User
from app.repositories import plant_repo, species_repo
from app.schemas.plant import (
    PlantCreate,
    PlantIdentifyRequest,
    PlantIdentifyResponse,
    PlantListItem,
    PlantResponse,
    PlantUpdate,
)
from app.services.care_service import create_initial_schedules

logger = logging.getLogger(__name__)


async def _generate_image_background(species_id: int) -> None:
    """Generate species image in background without blocking the request."""
    try:
        from app.database import async_session_maker
        from app.repositories import species_repo as _species_repo
        from app.services.species_image_service import ensure_species_image

        async with async_session_maker() as db:
            species = await _species_repo.get_by_id(db, species_id)
            if species:
                await ensure_species_image(db, species)
    except Exception as exc:
        logger.error("Background image generation failed: %s", exc)

router = APIRouter(prefix="/plants", tags=["plants"])


def _next_water_due(plant: Plant) -> datetime | None:
    """Find the nearest active water schedule's next_due."""
    water = [s for s in plant.care_schedules if s.care_type == "water" and s.is_active]
    return min((s.next_due for s in water), default=None)


# NOTE: /identify must be defined BEFORE /{plant_id} to avoid route shadowing.
@router.post("/identify", response_model=PlantIdentifyResponse, status_code=201)
async def identify_plant(
    data: PlantIdentifyRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Identify a plant from a base64-encoded image via GPT-4o,
    upload the photo to S3, create the plant + schedules, and return the result.
    """
    from app.services.identify_service import identify_and_save

    result = await identify_and_save(db, current_user, data.image_base64)
    return PlantIdentifyResponse(
        plant=result["plant"],
        species=result["species"],
        schedules=result["schedules"],
    )


@router.get("", response_model=list[PlantListItem])
async def get_plants(
    room_id: int | None = None,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[PlantListItem]:
    """List active plants for the current user (optionally filtered by room)."""
    plants = await plant_repo.get_user_plants(db, current_user.id, room_id)
    return [
        PlantListItem(
            id=p.id,
            nickname=p.nickname,
            photo_url=p.photo_url,
            species_common_name=p.species.common_name,
            species_image_url=p.species.image_url,
            next_water_due=_next_water_due(p),
        )
        for p in plants
    ]


@router.post("", response_model=PlantResponse, status_code=201)
async def create_plant(
    data: PlantCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Add a plant manually and create initial care schedules."""
    species = await species_repo.get_by_id(db, data.species_id)
    if species is None:
        raise HTTPException(status_code=404, detail="Species not found")

    asyncio.create_task(_generate_image_background(species.id))

    plant = await plant_repo.create(db, current_user.id, data.model_dump())
    await create_initial_schedules(db, plant.id, species, current_user.location)

    full_plant = await plant_repo.get_by_id(db, plant.id)
    assert full_plant is not None
    return full_plant


@router.get("/{plant_id}", response_model=PlantResponse)
async def get_plant(
    plant_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get full details of a single plant."""
    plant = await plant_repo.get_by_id(db, plant_id)
    if plant is None or plant.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Plant not found")
    return plant


@router.put("/{plant_id}", response_model=PlantResponse)
async def update_plant(
    plant_id: int,
    data: PlantUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Update plant details (only provided fields are changed)."""
    plant = await plant_repo.get_by_id(db, plant_id)
    if plant is None or plant.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Plant not found")
    return await plant_repo.update(db, plant_id, data.model_dump(exclude_unset=True))


@router.post("/{plant_id}/photo", response_model=PlantResponse)
async def upload_plant_photo(
    plant_id: int,
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Upload or replace plant photo."""
    from app.integrations.s3_client import upload_photo
    from app.models.photo import Photo
    from sqlalchemy import update

    plant = await plant_repo.get_by_id(db, plant_id)
    if plant is None or plant.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Plant not found")

    contents = await file.read()
    url, s3_key = await upload_photo(contents, content_type=file.content_type or "image/jpeg")

    plant.photo_url = url
    db.add(plant)

    await db.execute(
        update(Photo).where(Photo.plant_id == plant_id).values(is_primary=False)
    )

    photo = Photo(
        plant_id=plant_id,
        url=url,
        s3_key=s3_key,
        purpose="profile",
        is_primary=True,
    )
    db.add(photo)

    await db.commit()

    full_plant = await plant_repo.get_by_id(db, plant_id)
    return full_plant


@router.delete("/{plant_id}", status_code=204)
async def delete_plant(
    plant_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> None:
    """Soft-delete a plant (sets is_active=False and deactivates its schedules)."""
    plant = await plant_repo.get_by_id(db, plant_id)
    if plant is None or plant.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Plant not found")
    await plant_repo.soft_delete(db, plant_id)
