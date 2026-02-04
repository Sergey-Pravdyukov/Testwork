"""init schema

Revision ID: 0001_init
Revises:
Create Date: 2026-02-02

"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "0001_init"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "buildings",
        sa.Column("id", sa.Integer(), primary_key=True, nullable=False),
        sa.Column("address", sa.String(length=255), nullable=False),
        sa.Column("latitude", sa.Float(), nullable=False),
        sa.Column("longitude", sa.Float(), nullable=False),
    )
    op.create_index("ix_buildings_address", "buildings", ["address"], unique=True)

    op.create_table(
        "activities",
        sa.Column("id", sa.Integer(), primary_key=True, nullable=False),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column(
            "parent_id",
            sa.Integer(),
            sa.ForeignKey("activities.id", ondelete="RESTRICT"),
            nullable=True,
        ),
        sa.Column("level", sa.Integer(), nullable=False),
        sa.CheckConstraint("level >= 1 AND level <= 3", name="ck_activities_level_1_3"),
        sa.UniqueConstraint("parent_id", "name", name="uq_activities_parent_name"),
    )
    op.create_index("ix_activities_parent_id", "activities", ["parent_id"], unique=False)
    op.create_index("ix_activities_name", "activities", ["name"], unique=False)

    op.create_table(
        "organizations",
        sa.Column("id", sa.Integer(), primary_key=True, nullable=False),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column(
            "building_id",
            sa.Integer(),
            sa.ForeignKey("buildings.id", ondelete="RESTRICT"),
            nullable=False,
        ),
    )
    op.create_index("ix_organizations_name", "organizations", ["name"], unique=False)
    op.create_index("ix_organizations_building_id", "organizations", ["building_id"], unique=False)

    op.create_table(
        "organization_phones",
        sa.Column("id", sa.Integer(), primary_key=True, nullable=False),
        sa.Column(
            "organization_id",
            sa.Integer(),
            sa.ForeignKey("organizations.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("phone", sa.String(length=64), nullable=False),
        sa.UniqueConstraint("organization_id", "phone", name="uq_org_phone"),
    )
    op.create_index(
        "ix_org_phones_org_id", "organization_phones", ["organization_id"], unique=False
    )

    op.create_table(
        "organization_activities",
        sa.Column(
            "organization_id",
            sa.Integer(),
            sa.ForeignKey("organizations.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "activity_id",
            sa.Integer(),
            sa.ForeignKey("activities.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("organization_id", "activity_id"),
    )
    op.create_index(
        "ix_org_activities_activity_id", "organization_activities", ["activity_id"], unique=False
    )


def downgrade() -> None:
    op.drop_index("ix_org_activities_activity_id", table_name="organization_activities")
    op.drop_table("organization_activities")
    op.drop_index("ix_org_phones_org_id", table_name="organization_phones")
    op.drop_table("organization_phones")
    op.drop_index("ix_organizations_building_id", table_name="organizations")
    op.drop_index("ix_organizations_name", table_name="organizations")
    op.drop_table("organizations")
    op.drop_index("ix_activities_name", table_name="activities")
    op.drop_index("ix_activities_parent_id", table_name="activities")
    op.drop_table("activities")
    op.drop_index("ix_buildings_address", table_name="buildings")
    op.drop_table("buildings")
