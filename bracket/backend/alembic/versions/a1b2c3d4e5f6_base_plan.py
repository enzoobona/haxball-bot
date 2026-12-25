"""catalogo, inscripciones, grupos + copa y podio

Revision ID: a1b2c3d4e5f6
Revises: d3f7a9b1c204
"""

import sqlalchemy as sa

from alembic import op
from bracket.schema import (
    catalog_teams,
    group_cup_settings,
    tournament_results,
    tournament_signups,
)

revision: str | None = "a1b2c3d4e5f6"
down_revision: str | None = "d3f7a9b1c204"
branch_labels: str | None = None
depends_on: str | None = None

NEW_TABLES = [catalog_teams, tournament_signups, group_cup_settings, tournament_results]


def upgrade() -> None:
    for table in NEW_TABLES:
        table.create(op.get_bind())

    op.add_column(
        "tournaments",
        sa.Column("signup_enabled", sa.Boolean(), nullable=False, server_default="f"),
    )
    op.add_column("tournaments", sa.Column("signup_capacity", sa.Integer()))
    op.add_column("tournaments", sa.Column("signup_closes_at", sa.DateTime(timezone=True)))
    op.add_column("tournaments", sa.Column("announcement", sa.Text()))
    op.add_column("teams", sa.Column("catalog_team_id", sa.BigInteger()))
    op.create_foreign_key(
        "teams_catalog_team_id_fkey",
        "teams",
        "catalog_teams",
        ["catalog_team_id"],
        ["id"],
        ondelete="SET NULL",
    )
    op.create_index("ix_teams_catalog_team_id", "teams", ["catalog_team_id"])


def downgrade() -> None:
    op.drop_column("teams", "catalog_team_id")
    for name in ("announcement", "signup_closes_at", "signup_capacity", "signup_enabled"):
        op.drop_column("tournaments", name)
    for table in reversed(NEW_TABLES):
        table.drop(op.get_bind())
    for enum in ("catalog_team_kind", "signup_status"):
        sa.Enum(name=enum).drop(op.get_bind(), checkfirst=True)
