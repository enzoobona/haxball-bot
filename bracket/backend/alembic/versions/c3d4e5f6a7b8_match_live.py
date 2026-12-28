"""partido en vivo

Revision ID: c3d4e5f6a7b8
Revises: b2c3d4e5f6a7
"""

from alembic import op
from bracket.schema import match_live

revision: str | None = "c3d4e5f6a7b8"
down_revision: str | None = "b2c3d4e5f6a7"
branch_labels: str | None = None
depends_on: str | None = None


def upgrade() -> None:
    match_live.create(op.get_bind())


def downgrade() -> None:
    match_live.drop(op.get_bind())
