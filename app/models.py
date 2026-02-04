from __future__ import annotations

from typing import List, Optional

from sqlalchemy import (
    CheckConstraint,
    Column,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Table,
    UniqueConstraint,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


organization_activities = Table(
    "organization_activities",
    Base.metadata,
    Column("organization_id", ForeignKey("organizations.id", ondelete="CASCADE"), primary_key=True),
    Column("activity_id", ForeignKey("activities.id", ondelete="CASCADE"), primary_key=True),
    Index("ix_org_activities_activity_id", "activity_id"),
)


class Building(Base):
    __tablename__ = "buildings"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    address: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    latitude: Mapped[float] = mapped_column(Float, nullable=False)
    longitude: Mapped[float] = mapped_column(Float, nullable=False)

    organizations: Mapped[List["Organization"]] = relationship(back_populates="building")


class Organization(Base):
    __tablename__ = "organizations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(255), index=True, nullable=False)
    building_id: Mapped[int] = mapped_column(
        ForeignKey("buildings.id", ondelete="RESTRICT"), index=True, nullable=False
    )

    building: Mapped[Building] = relationship(back_populates="organizations")
    phones: Mapped[List["OrganizationPhone"]] = relationship(
        back_populates="organization", cascade="all, delete-orphan"
    )
    activities: Mapped[List["Activity"]] = relationship(
        secondary=organization_activities, back_populates="organizations"
    )


class OrganizationPhone(Base):
    __tablename__ = "organization_phones"
    __table_args__ = (
        UniqueConstraint("organization_id", "phone", name="uq_org_phone"),
        Index("ix_org_phones_org_id", "organization_id"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    organization_id: Mapped[int] = mapped_column(
        ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False
    )
    phone: Mapped[str] = mapped_column(String(64), nullable=False)

    organization: Mapped[Organization] = relationship(back_populates="phones")


class Activity(Base):
    __tablename__ = "activities"
    __table_args__ = (
        CheckConstraint("level >= 1 AND level <= 3", name="ck_activities_level_1_3"),
        UniqueConstraint("parent_id", "name", name="uq_activities_parent_name"),
        Index("ix_activities_parent_id", "parent_id"),
        Index("ix_activities_name", "name"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    parent_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("activities.id", ondelete="RESTRICT"), nullable=True
    )
    level: Mapped[int] = mapped_column(Integer, nullable=False)

    parent: Mapped[Optional["Activity"]] = relationship(remote_side=[id], back_populates="children")
    children: Mapped[List["Activity"]] = relationship(back_populates="parent")

    organizations: Mapped[List[Organization]] = relationship(
        secondary=organization_activities, back_populates="activities"
    )
