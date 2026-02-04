from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.db import get_db
from app.schemas import ActivityCreate, ActivityOut, ActivityUpdate, OrganizationListOut
from app.services import create_activity, list_organizations_by_activity, update_activity


router = APIRouter()


@router.get("/{activity_id}/organizations", response_model=list[OrganizationListOut])
def get_organizations_by_activity(
    activity_id: int,
    include_children: bool = Query(default=False),
    db: Session = Depends(get_db),
):
    """Список организаций по activity_id (опционально включая дочерние activity)."""
    return list_organizations_by_activity(
        db, activity_id=activity_id, include_children=include_children
    )


@router.post("", response_model=ActivityOut, status_code=201)
def post_activity(payload: ActivityCreate, db: Session = Depends(get_db)):
    """Создать activity (дерево ограничено 3 уровнями)."""
    return create_activity(db, name=payload.name, parent_id=payload.parent_id)


@router.patch("/{activity_id}", response_model=ActivityOut)
def patch_activity(activity_id: int, payload: ActivityUpdate, db: Session = Depends(get_db)):
    """Обновить activity (смена parent_id запрещена, чтобы не пересчитывать уровни поддерева)."""
    return update_activity(
        db, activity_id=activity_id, name=payload.name, parent_id=payload.parent_id
    )
