from __future__ import annotations

from typing import List, Optional

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app import models


def list_buildings(db: Session, limit: int = 100, offset: int = 0) -> List[models.Building]:
    stmt = select(models.Building).order_by(models.Building.id).limit(limit).offset(offset)
    return list(db.scalars(stmt).all())


def get_building_by_id(db: Session, building_id: int) -> Optional[models.Building]:
    return db.get(models.Building, building_id)


def get_organization_detail(db: Session, organization_id: int) -> Optional[models.Organization]:
    stmt = (
        select(models.Organization)
        .where(models.Organization.id == organization_id)
        .options(
            selectinload(models.Organization.building),
            selectinload(models.Organization.phones),
            selectinload(models.Organization.activities),
        )
    )
    return db.scalars(stmt).first()


def list_organizations_in_building(db: Session, building_id: int) -> List[models.Organization]:
    stmt = (
        select(models.Organization)
        .where(models.Organization.building_id == building_id)
        .order_by(models.Organization.id)
        .options(
            selectinload(models.Organization.phones), selectinload(models.Organization.activities)
        )
    )
    return list(db.scalars(stmt).all())


def search_organizations_by_name(
    db: Session, q: str, limit: int = 50, offset: int = 0
) -> List[models.Organization]:
    stmt = (
        select(models.Organization)
        .where(models.Organization.name.ilike(f"%{q}%"))
        .order_by(models.Organization.id)
        .limit(limit)
        .offset(offset)
        .options(
            selectinload(models.Organization.phones), selectinload(models.Organization.activities)
        )
    )
    return list(db.scalars(stmt).all())


def get_activity_by_id(db: Session, activity_id: int) -> Optional[models.Activity]:
    return db.get(models.Activity, activity_id)


def get_activity_by_name(db: Session, activity_name: str) -> Optional[models.Activity]:
    return db.scalars(select(models.Activity).where(models.Activity.name == activity_name)).first()
