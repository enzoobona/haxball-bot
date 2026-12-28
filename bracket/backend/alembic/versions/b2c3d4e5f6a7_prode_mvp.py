"""prode y figura del partido

Revision ID: b2c3d4e5f6a7
Revises: a1b2c3d4e5f6
"""

from alembic import op
from bracket.schema import match_fan_state, mvp_votes, prode_predictions

revision: str | None = "b2c3d4e5f6a7"
down_revision: str | None = "a1b2c3d4e5f6"
branch_labels: str | None = None
depends_on: str | None = None

NEW_TABLES = [prode_predictions, mvp_votes, match_fan_state]


def upgrade() -> None:
    for table in NEW_TABLES:
        table.create(op.get_bind())


def downgrade() -> None:
    for table in reversed(NEW_TABLES):
        table.drop(op.get_bind())
