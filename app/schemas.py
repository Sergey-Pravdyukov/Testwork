from __future__ import annotations

from typing import List, Optional

from pydantic import BaseModel, ConfigDict, Field


class BuildingOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    address: str
    latitude: float = Field(..., ge=-90, le=90, examples=[55.75])
    longitude: float = Field(..., ge=-180, le=180, examples=[37.61])


class ActivityOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    parent_id: Optional[int]
    level: int


class OrganizationPhoneOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    phone: str = Field(examples=["+7-900-001-00"])


class OrganizationListOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    building_id: int
    phones: List[OrganizationPhoneOut] = []
    activities: List[ActivityOut] = []


class OrganizationDetailOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    building: BuildingOut
    phones: List[OrganizationPhoneOut] = []
    activities: List[ActivityOut] = []


class ActivityCreate(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    parent_id: Optional[int] = None


class ActivityUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=1, max_length=255)
    parent_id: Optional[int] = None
