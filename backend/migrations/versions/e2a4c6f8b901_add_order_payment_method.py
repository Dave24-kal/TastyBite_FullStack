"""add order payment method

Revision ID: e2a4c6f8b901
Revises: d16a0a9b5e17
Create Date: 2026-12-03 10:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'e2a4c6f8b901'
down_revision: Union[str, Sequence[str], None] = 'd16a0a9b5e17'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    # Existing orders were all cash on delivery.
    op.add_column(
        'orders',
        sa.Column(
            'payment_method',
            sa.String(length=30),
            server_default='cash_on_delivery',
            nullable=False,
        ),
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_column('orders', 'payment_method')
