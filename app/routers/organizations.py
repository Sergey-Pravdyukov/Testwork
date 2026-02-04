from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.db import get_db
from app.schemas import OrganizationDetailOut, OrganizationListOut
from app.services import get_organization_detail, search_organizations_by_name


router = APIRouter()


@router.get("/search", response_model=list[OrganizationListOut])
def search_organizations(
    q: str = Query(min_length=1),
    limit: int = Query(default=50, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
):
    """Поиск организаций по названию (`ILIKE %q%` / `LIKE %q%`)."""
    return search_organizations_by_name(db, q=q, limit=limit, offset=offset)


@router.get("/{organization_id}", response_model=OrganizationDetailOut)
def get_organization(organization_id: int, db: Session = Depends(get_db)):
    """Детальная информация об организации: здание + телефоны + деятельности."""
    return get_organization_detail(db, organization_id=organization_id)
