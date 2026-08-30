"""add hybrid jsonb document columns

Revision ID: 5e9c71a3d820
Revises: 1a9b53a4c270
Create Date: 2026-08-08 15:20:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '5e9c71a3d820'
down_revision: Union[str, Sequence[str], None] = '1a9b53a4c270'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column('documents', sa.Column('ocr_data', sa.JSON(), nullable=True))
    op.add_column('documents', sa.Column('extracted_data', sa.JSON(), nullable=True))
    op.add_column('documents', sa.Column('validation_data', sa.JSON(), nullable=True))


def downgrade() -> None:
    op.drop_column('documents', 'validation_data')
    op.drop_column('documents', 'extracted_data')
    op.drop_column('documents', 'ocr_data')
