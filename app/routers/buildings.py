from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.db import get_db
from app.schemas import BuildingOut, OrganizationListOut
from app.services import list_buildings, list_organizations_in_building


router = APIRouter()


@router.get("", response_model=list[BuildingOut])
def get_buildings(
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
):
    """Список зданий (пагинация limit/offset)."""
    return list_buildings(db, limit=limit, offset=offset)


@router.get("/{building_id}/organizations", response_model=list[OrganizationListOut])
def get_building_organizations(building_id: int, db: Session = Depends(get_db)):
    """Список организаций в здании (включает телефоны и деятельности)."""
    return list_organizations_in_building(db, building_id=building_id)
