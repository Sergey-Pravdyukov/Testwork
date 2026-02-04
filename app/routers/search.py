from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.db import get_db
from app.errors import bad_request
from app.schemas import OrganizationListOut
from app.services import (
    geo_search_organizations_bbox,
    geo_search_organizations_radius,
    list_organizations_by_activity,
    list_organizations_by_activity_name,
)


router = APIRouter()


@router.get("/geo", response_model=list[OrganizationListOut])
def search_geo(
    lat: float | None = Query(default=None, ge=-90, le=90),
    lon: float | None = Query(default=None, ge=-180, le=180),
    radius_m: float | None = Query(default=None, gt=0),
    lat_min: float | None = Query(default=None, ge=-90, le=90),
    lat_max: float | None = Query(default=None, ge=-90, le=90),
    lon_min: float | None = Query(default=None, ge=-180, le=180),
    lon_max: float | None = Query(default=None, ge=-180, le=180),
    db: Session = Depends(get_db),
):
    """Геопоиск организаций: либо radius-режим (lat/lon/radius_m), либо bbox-режим (lat_min/lat_max/lon_min/lon_max)."""
    radius_mode = lat is not None and lon is not None and radius_m is not None
    bbox_mode = (
        lat_min is not None and lat_max is not None and lon_min is not None and lon_max is not None
    )
    if radius_mode == bbox_mode:  # either both true or both false
        raise bad_request(
            "Provide exactly one mode: (lat, lon, radius_m) OR (lat_min, lat_max, lon_min, lon_max)",
            code="geo_search_invalid_mode",
        )

    if radius_mode:
        return geo_search_organizations_radius(db, lat=lat, lon=lon, radius_m=radius_m)  # type: ignore[arg-type]
    return geo_search_organizations_bbox(  # type: ignore[arg-type]
        db, lat_min=lat_min, lat_max=lat_max, lon_min=lon_min, lon_max=lon_max
    )


@router.get("/activity", response_model=list[OrganizationListOut])
def search_by_activity(
    activity_id: int | None = Query(default=None, ge=1),
    activity_name: str | None = Query(default=None, min_length=1),
    include_children: bool = Query(default=True),
    db: Session = Depends(get_db),
):
    """Поиск организаций по activity_id или activity_name (опционально включая дочерние activity)."""
    if (activity_id is None) == (activity_name is None):
        raise bad_request(
            "Provide exactly one: activity_id OR activity_name", code="activity_search_invalid_mode"
        )
    if activity_id is not None:
        return list_organizations_by_activity(
            db, activity_id=activity_id, include_children=include_children
        )
    return list_organizations_by_activity_name(  # type: ignore[arg-type]
        db, activity_name=activity_name, include_children=include_children
    )
