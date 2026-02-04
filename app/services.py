from __future__ import annotations

from typing import List, Optional

from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app import models
from app import repositories
from app.errors import bad_request, not_found


def list_buildings(db: Session, limit: int = 100, offset: int = 0) -> List[models.Building]:
    return repositories.list_buildings(db, limit=limit, offset=offset)


def get_organization_detail(db: Session, organization_id: int) -> models.Organization:
    org = repositories.get_organization_detail(db, organization_id=organization_id)
    if not org:
        raise not_found("Organization not found", code="organization_not_found")
    return org


def list_organizations_in_building(db: Session, building_id: int) -> List[models.Organization]:
    building = repositories.get_building_by_id(db, building_id=building_id)
    if not building:
        raise not_found("Building not found", code="building_not_found")
    return repositories.list_organizations_in_building(db, building_id=building_id)


def search_organizations_by_name(
    db: Session, q: str, limit: int = 50, offset: int = 0
) -> List[models.Organization]:
    return repositories.search_organizations_by_name(db, q=q, limit=limit, offset=offset)


def _activity_descendant_ids_cte(activity_id: int):
    # PostgreSQL recursive CTE
    base = select(models.Activity.id).where(models.Activity.id == activity_id)
    cte = base.cte(name="activity_tree", recursive=True)
    cte = cte.union_all(select(models.Activity.id).where(models.Activity.parent_id == cte.c.id))
    return cte


def list_organizations_by_activity(
    db: Session, activity_id: int, include_children: bool
) -> List[models.Organization]:
    activity = repositories.get_activity_by_id(db, activity_id=activity_id)
    if not activity:
        raise not_found("Activity not found", code="activity_not_found")
    if include_children:
        cte = _activity_descendant_ids_cte(activity_id)
        activity_ids = select(cte.c.id)
    else:
        activity_ids = [activity_id]

    stmt = (
        select(models.Organization)
        .join(
            models.organization_activities,
            models.organization_activities.c.organization_id == models.Organization.id,
        )
        .where(models.organization_activities.c.activity_id.in_(activity_ids))
        .order_by(models.Organization.id)
        .options(
            selectinload(models.Organization.phones), selectinload(models.Organization.activities)
        )
        .distinct()
    )
    return list(db.scalars(stmt).all())


def list_organizations_by_activity_name(
    db: Session, activity_name: str, include_children: bool
) -> List[models.Organization]:
    activity = repositories.get_activity_by_name(db, activity_name=activity_name)
    if not activity:
        raise not_found("Activity not found", code="activity_not_found")
    return list_organizations_by_activity(db, activity.id, include_children=include_children)


def geo_search_organizations_radius(
    db: Session, lat: float, lon: float, radius_m: float
) -> List[models.Organization]:
    # Haversine in SQL (PostgreSQL): distance in meters
    r = 6371000.0
    lat1 = func.radians(lat)
    lon1 = func.radians(lon)
    lat2 = func.radians(models.Building.latitude)
    lon2 = func.radians(models.Building.longitude)
    dlat = lat2 - lat1
    dlon = lon2 - lon1
    a = func.pow(func.sin(dlat / 2), 2) + func.cos(lat1) * func.cos(lat2) * func.pow(
        func.sin(dlon / 2), 2
    )
    c = 2 * func.asin(func.sqrt(a))
    distance_m = r * c

    stmt = (
        select(models.Organization)
        .join(models.Building, models.Organization.building_id == models.Building.id)
        .where(distance_m <= radius_m)
        .order_by(models.Organization.id)
        .options(
            selectinload(models.Organization.phones), selectinload(models.Organization.activities)
        )
        .distinct()
    )
    return list(db.scalars(stmt).all())


def geo_search_organizations_bbox(
    db: Session, lat_min: float, lat_max: float, lon_min: float, lon_max: float
) -> List[models.Organization]:
    stmt = (
        select(models.Organization)
        .join(models.Building, models.Organization.building_id == models.Building.id)
        .where(models.Building.latitude.between(lat_min, lat_max))
        .where(models.Building.longitude.between(lon_min, lon_max))
        .order_by(models.Organization.id)
        .options(
            selectinload(models.Organization.phones), selectinload(models.Organization.activities)
        )
        .distinct()
    )
    return list(db.scalars(stmt).all())


def create_activity(db: Session, name: str, parent_id: Optional[int]) -> models.Activity:
    if parent_id is None:
        level = 1
    else:
        parent = repositories.get_activity_by_id(db, activity_id=parent_id)
        if not parent:
            raise not_found("Parent activity not found", code="parent_activity_not_found")
        if parent.level >= 3:
            raise bad_request(
                "Activity depth limit (3 levels) exceeded",
                code="activity_depth_limit_exceeded",
                details={"max_level": 3},
            )
        level = parent.level + 1

    activity = models.Activity(name=name, parent_id=parent_id, level=level)
    db.add(activity)
    db.commit()
    db.refresh(activity)
    return activity


def update_activity(
    db: Session, activity_id: int, name: Optional[str], parent_id: Optional[int]
) -> models.Activity:
    activity = repositories.get_activity_by_id(db, activity_id=activity_id)
    if not activity:
        raise not_found("Activity not found", code="activity_not_found")

    # To keep level fields consistent and avoid complex subtree rewrites, disallow re-parenting.
    if parent_id is not None and parent_id != activity.parent_id:
        raise bad_request(
            "Changing parent_id is not supported (would require subtree level recalculation)",
            code="activity_reparent_not_supported",
        )

    if name is not None:
        activity.name = name
    db.commit()
    db.refresh(activity)
    return activity
