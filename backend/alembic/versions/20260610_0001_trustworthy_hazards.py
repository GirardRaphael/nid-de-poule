"""Create the trustworthy hazard data model and upgrade legacy SQLite databases."""

from datetime import datetime

from alembic import op
import sqlalchemy as sa

from app.db.database import Base
from app import models  # noqa: F401

revision = "20260610_0001"
down_revision = None
branch_labels = None
depends_on = None


def _column_names(inspector: sa.Inspector, table: str) -> set[str]:
    return {column["name"] for column in inspector.get_columns(table)}


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    tables = set(inspector.get_table_names())
    application_tables = tables - {"alembic_version"}

    if not application_tables:
        Base.metadata.create_all(bind=bind)
        return

    if "potholes" in tables:
        pothole_columns = _column_names(inspector, "potholes")
        if "confidence_score" not in pothole_columns:
            op.add_column(
                "potholes",
                sa.Column("confidence_score", sa.Float(), nullable=False, server_default="50"),
            )
        op.create_index(
            "ix_potholes_status",
            "potholes",
            ["status"],
            unique=False,
            if_not_exists=True,
        )

    if "roads" in tables:
        road_columns = _column_names(inspector, "roads")
        if "road_name_key" not in road_columns:
            op.add_column("roads", sa.Column("road_name_key", sa.String(160), nullable=True))
        if "city_key" not in road_columns:
            op.add_column("roads", sa.Column("city_key", sa.String(120), nullable=True))

        roads = bind.execute(sa.text("SELECT id, road_name, city FROM roads ORDER BY id")).mappings()
        used_keys: set[tuple[str, str]] = set()
        for road in roads:
            name_key = " ".join((road["road_name"] or "").casefold().split())
            city_key = " ".join((road["city"] or "").casefold().split())
            pair = (name_key, city_key)
            if pair in used_keys:
                name_key = f"{name_key}#{road['id']}"
            used_keys.add((name_key, city_key))
            bind.execute(
                sa.text(
                    "UPDATE roads SET road_name_key=:name_key, city_key=:city_key WHERE id=:road_id"
                ),
                {"name_key": name_key, "city_key": city_key, "road_id": road["id"]},
            )

        with op.batch_alter_table("roads") as batch:
            batch.alter_column("road_name_key", existing_type=sa.String(160), nullable=False)
            batch.alter_column("city_key", existing_type=sa.String(120), nullable=False)
            batch.create_unique_constraint(
                "uq_road_name_city_key", ["road_name_key", "city_key"]
            )
            batch.create_index("ix_roads_road_name_key", ["road_name_key"])
            batch.create_index("ix_roads_city_key", ["city_key"])

    if "confirmations" in tables:
        confirmation_columns = _column_names(inspector, "confirmations")
        if "updated_at" not in confirmation_columns:
            op.add_column(
                "confirmations",
                sa.Column("updated_at", sa.DateTime(), nullable=True),
            )
        timestamp = datetime.utcnow()
        bind.execute(
            sa.text("UPDATE confirmations SET updated_at=COALESCE(updated_at, created_at, :now)"),
            {"now": timestamp},
        )
        bind.execute(
            sa.text(
                "UPDATE confirmations SET user_id=('legacy-' || id) WHERE user_id IS NULL"
            )
        )
        with op.batch_alter_table("confirmations") as batch:
            batch.alter_column(
                "user_id",
                existing_type=sa.Integer(),
                type_=sa.String(128),
                nullable=False,
            )
            batch.alter_column("updated_at", existing_type=sa.DateTime(), nullable=False)
            batch.create_unique_constraint(
                "uq_confirmation_pothole_user", ["pothole_id", "user_id"]
            )


def downgrade() -> None:
    # The migration intentionally preserves application data. Destructive downgrades
    # should be performed from a backup rather than silently dropping trust metadata.
    pass
