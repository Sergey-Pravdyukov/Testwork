from __future__ import annotations

import os
import random

from sqlalchemy import inspect
from sqlalchemy import select

from app.db import SessionLocal, engine
from app.models import Activity, Building, Organization, OrganizationPhone, organization_activities


def seed() -> None:
    # Seed should rely on Alembic migrations, not SQLAlchemy create_all, to keep schema reproducible.
    inspector = inspect(engine)
    if not inspector.has_table("alembic_version"):
        raise RuntimeError(
            "Database is not migrated (missing alembic_version). "
            "Run `alembic upgrade head` before seeding."
        )

    # Seed sizes (per TASKS.md 3.1).
    # Buildings: 5–20, Organizations: 20–100. Keep defaults within those bounds.
    buildings_count = int(os.getenv("SEED_BUILDINGS", "10"))
    orgs_count = int(os.getenv("SEED_ORGS", "40"))

    if not (5 <= buildings_count <= 20):
        raise ValueError("SEED_BUILDINGS must be in range [5, 20].")
    if not (20 <= orgs_count <= 100):
        raise ValueError("SEED_ORGS must be in range [20, 100].")

    random.seed(42)

    with SessionLocal() as db:
        existing = db.scalar(select(Organization.id).limit(1))
        if existing is not None:
            print("DB already seeded; nothing to do.")
            return

        buildings = [
            # Several points in one city (Moscow-ish) to make geo search meaningful.
            Building(
                address=f"Test Address {i}",
                latitude=55.75 + i * 0.01,
                longitude=37.61 + i * 0.01,
            )
            for i in range(1, buildings_count + 1)
        ]
        db.add_all(buildings)
        db.flush()

        # Activities tree (<= 3 levels)
        food = Activity(name="Еда", parent_id=None, level=1)
        cars = Activity(name="Автомобили", parent_id=None, level=1)
        db.add_all([food, cars])
        db.flush()

        meat = Activity(name="Зернобобовая продукция", parent_id=food.id, level=2)
        milk = Activity(name="Молочная продукция", parent_id=food.id, level=2)
        trucks = Activity(name="Грузовые", parent_id=cars.id, level=2)
        passenger = Activity(name="Легковые", parent_id=cars.id, level=2)
        db.add_all([meat, milk, trucks, passenger])
        db.flush()

        parts = Activity(name="Запчасти", parent_id=passenger.id, level=3)
        accessories = Activity(name="Аксессуары", parent_id=passenger.id, level=3)
        db.add_all([parts, accessories])
        db.flush()

        activities = db.scalars(select(Activity)).all()

        # Organizations + phones + activities
        orgs: list[Organization] = []
        for i in range(1, orgs_count + 1):
            org = Organization(name=f"Организация {i}", building_id=random.choice(buildings).id)
            db.add(org)
            db.flush()

            # 1-3 phones
            for p in range(random.randint(1, 3)):
                phone = OrganizationPhone(organization_id=org.id, phone=f"+7-900-{i:03d}-{p:02d}")
                db.add(phone)

            # 1-3 activities (random)
            chosen = random.sample(activities, k=random.randint(1, 3))
            for act in chosen:
                db.execute(
                    organization_activities.insert().values(
                        organization_id=org.id, activity_id=act.id
                    )
                )

            orgs.append(org)

        db.commit()
        print(f"Seeded: buildings={len(buildings)}, activities={len(activities)}, orgs={len(orgs)}")


if __name__ == "__main__":
    seed()
