"""merge heads

Revision ID: 020696357bcf
Revises: 0c9afc7f3615, 7da012a3521a
Create Date: 2026-08-10 21:01:39.983293

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '020696357bcf'
down_revision: Union[str, Sequence[str], None] = ('0c9afc7f3615', '7da012a3521a')
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    pass


def downgrade() -> None:
    """Downgrade schema."""
    pass
