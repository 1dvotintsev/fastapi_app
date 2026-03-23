from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.dependencies import get_current_user, get_db
from app.models.user import User
from app.repositories import room_repo
from app.schemas.room import RoomCreate, RoomResponse, RoomUpdate

router = APIRouter(prefix="/rooms", tags=["rooms"])


@router.get("", response_model=list[RoomResponse])
async def get_rooms(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list:
    """List all rooms belonging to the current user."""
    return await room_repo.get_user_rooms(db, current_user.id)


@router.post("", response_model=RoomResponse, status_code=201)
async def create_room(
    data: RoomCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Create a new room for the current user."""
    return await room_repo.create(db, current_user.id, data.model_dump())


@router.put("/{room_id}", response_model=RoomResponse)
async def update_room(
    room_id: int,
    data: RoomUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Update room details (only provided fields are changed)."""
    room = await room_repo.get_by_id(db, room_id)
    if room is None or room.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Room not found")
    return await room_repo.update(db, room_id, data.model_dump(exclude_unset=True))


@router.delete("/{room_id}", status_code=204)
async def delete_room(
    room_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> None:
    """Delete a room (fails if plants are still assigned to it)."""
    room = await room_repo.get_by_id(db, room_id)
    if room is None or room.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Room not found")
    await room_repo.delete(db, room_id)
