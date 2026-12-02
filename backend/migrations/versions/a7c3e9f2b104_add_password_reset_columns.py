"""add password reset columns

Revision ID: a7c3e9f2b104
Revises: 325a1406e704
Create Date: 2026-12-02 12:00:00.000000

Idempotent: the columns may already exist (they were first added by hand).
reset_token_expires is converted to TIMESTAMPTZ, and any outstanding
reset tokens are cleared, because tokens are now stored hashed.
"""
from typing import Sequence, Union

from alembic import op


# revision identifiers, used by Alembic.
revision: str = 'a7c3e9f2b104'
down_revision: Union[str, Sequence[str], None] = '325a1406e704'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.execute("ALTER TABLE users ADD COLUMN IF NOT EXISTS reset_token VARCHAR(255)")
    op.execute("ALTER TABLE users ADD COLUMN IF NOT EXISTS reset_token_expires TIMESTAMPTZ")
    op.execute("UPDATE users SET reset_token = NULL, reset_token_expires = NULL")
    op.execute(
        "ALTER TABLE users ALTER COLUMN reset_token_expires TYPE TIMESTAMPTZ "
        "USING reset_token_expires AT TIME ZONE 'UTC'"
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_column('users', 'reset_token_expires')
    op.drop_column('users', 'reset_token')
