"""add users, auth tokens and handoff participants

Handoffs that exist before this migration get no sender or receiver, so no account can open them (D-019).

Revision ID: 19a9e3477ec8
Revises: e20f6d291cca
Create Date: 2026-12-02 11:20:49.118428

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = '19a9e3477ec8'
down_revision: str | Sequence[str] | None = 'e20f6d291cca'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table(
        'users',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('username', sa.String(length=32), nullable=False),
        sa.Column('password_hash', sa.String(length=200), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('username'),
    )
    op.create_table(
        'auth_tokens',
        sa.Column('token_hash', sa.String(length=64), nullable=False),
        sa.Column('user_id', sa.Integer(), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(['user_id'], ['users.id']),
        sa.PrimaryKeyConstraint('token_hash'),
    )
    op.create_index(op.f('ix_auth_tokens_user_id'), 'auth_tokens', ['user_id'], unique=False)
    # batch mode: SQLite cannot add a foreign key with ALTER TABLE
    with op.batch_alter_table('handoffs') as batch:
        batch.add_column(sa.Column('sender_id', sa.Integer(), nullable=True))
        batch.add_column(sa.Column('receiver_id', sa.Integer(), nullable=True))
        batch.create_index(batch.f('ix_handoffs_sender_id'), ['sender_id'], unique=False)
        batch.create_index(batch.f('ix_handoffs_receiver_id'), ['receiver_id'], unique=False)
        batch.create_foreign_key('fk_handoffs_sender_id', 'users', ['sender_id'], ['id'])
        batch.create_foreign_key('fk_handoffs_receiver_id', 'users', ['receiver_id'], ['id'])


def downgrade() -> None:
    """Downgrade schema."""
    with op.batch_alter_table('handoffs') as batch:
        batch.drop_constraint('fk_handoffs_receiver_id', type_='foreignkey')
        batch.drop_constraint('fk_handoffs_sender_id', type_='foreignkey')
        batch.drop_index(batch.f('ix_handoffs_receiver_id'))
        batch.drop_index(batch.f('ix_handoffs_sender_id'))
        batch.drop_column('receiver_id')
        batch.drop_column('sender_id')
    op.drop_index(op.f('ix_auth_tokens_user_id'), table_name='auth_tokens')
    op.drop_table('auth_tokens')
    op.drop_table('users')
