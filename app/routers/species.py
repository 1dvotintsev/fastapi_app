import asyncio
import logging

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.dependencies import get_current_user, get_db
from app.models.user import User
from app.repositories import species_repo
from app.schemas.species import SpeciesResponse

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

router = APIRouter(prefix="/species", tags=["species"])


@router.get("", response_model=list[SpeciesResponse])
async def search_species(
    q: str | None = None,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list:
    """Search plant species by name (common or scientific)."""
    return await species_repo.search(db, q)


@router.get("/{species_id}", response_model=SpeciesResponse)
async def get_species(
    species_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get a single plant species by ID."""
    species = await species_repo.get_by_id(db, species_id)
    if species is None:
        raise HTTPException(status_code=404, detail="Species not found")
    asyncio.create_task(_generate_image_background(species.id))
    return species
