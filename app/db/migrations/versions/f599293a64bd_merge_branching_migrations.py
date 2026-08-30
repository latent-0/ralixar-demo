"""merge branching migrations

Revision ID: f599293a64bd
Revises: 1668e431d83b, 6dc70aca5a1f, 9a1b2c3d4e5f
Create Date: 2026-08-22 14:49:39.431165

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'f599293a64bd'
down_revision: Union[str, Sequence[str], None] = ('1668e431d83b', '6dc70aca5a1f', '9a1b2c3d4e5f')
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    pass


def downgrade() -> None:
    """Downgrade schema."""
    pass
