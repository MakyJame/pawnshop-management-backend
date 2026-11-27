"""add start date new check constraint

Revision ID: c2d7006d6893
Revises: 62a67ea96c47
Create Date: 2026-11-26 17:54:21.046416

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'c2d7006d6893'
down_revision: Union[str, Sequence[str], None] = '62a67ea96c47'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""

    op.create_check_constraint(
        "ck_pawn_contracts_start_date_new_gte_start_date",
        "pawn_contracts",
        "start_date_new >= start_date",
    )

def downgrade() -> None:
    """Downgrade schema."""

    op.drop_constraint(
        "ck_pawn_contracts_start_date_new_gte_start_date",
        "pawn_contracts",
        type_="check",
    )
