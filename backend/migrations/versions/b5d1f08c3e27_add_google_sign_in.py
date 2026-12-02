"""add google sign-in

Revision ID: b5d1f08c3e27
Revises: a7c3e9f2b104
Create Date: 2026-12-02 14:00:00.000000

Adds users.google_id and lets phone / password_hash be NULL, because users
who sign up with Google have neither.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'b5d1f08c3e27'
down_revision: Union[str, Sequence[str], None] = 'a7c3e9f2b104'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column('users', sa.Column('google_id', sa.String(length=255), nullable=True))
    op.create_unique_constraint('uq_users_google_id', 'users', ['google_id'])
    op.alter_column('users', 'phone', existing_type=sa.String(length=20), nullable=True)
    op.alter_column('users', 'password_hash', existing_type=sa.String(length=255), nullable=True)


def downgrade() -> None:
    """Downgrade schema. Fails if Google-only users (no phone/password) exist."""
    op.alter_column('users', 'password_hash', existing_type=sa.String(length=255), nullable=False)
    op.alter_column('users', 'phone', existing_type=sa.String(length=20), nullable=False)
    op.drop_constraint('uq_users_google_id', 'users', type_='unique')
    op.drop_column('users', 'google_id')
