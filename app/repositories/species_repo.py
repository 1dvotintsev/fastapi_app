from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.plant_species import PlantSpecies


async def get_by_id(db: AsyncSession, species_id: int) -> PlantSpecies | None:
    result = await db.execute(select(PlantSpecies).where(PlantSpecies.id == species_id))
    return result.scalar_one_or_none()


async def search(db: AsyncSession, query: str | None, limit: int = 20) -> list[PlantSpecies]:
    stmt = select(PlantSpecies)
    if query:
        stmt = stmt.where(
            or_(
                PlantSpecies.common_name.ilike(f"%{query}%"),
                PlantSpecies.scientific_name.ilike(f"%{query}%"),
            )
        )
    stmt = stmt.limit(limit)
    result = await db.execute(stmt)
    return list(result.scalars().all())


async def create_or_update(db: AsyncSession, data: dict) -> PlantSpecies:
    species = PlantSpecies(**data)
    db.add(species)
    await db.commit()
    await db.refresh(species)
    return species
