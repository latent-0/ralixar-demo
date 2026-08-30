"""merge_heads_for_sanctions

Revision ID: 0c9ca4c9e865
Revises: 5212d1ea78a4, 5e9c71a3d820
Create Date: 2026-08-13 20:49:10.772410

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '0c9ca4c9e865'
down_revision: Union[str, Sequence[str], None] = ('5212d1ea78a4', '5e9c71a3d820')
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    pass


def downgrade() -> None:
    """Downgrade schema."""
    pass
