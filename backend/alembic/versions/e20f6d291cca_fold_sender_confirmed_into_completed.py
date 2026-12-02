"""fold sender_confirmed into completed

Confirming now completes a handoff (D-014), so the sender_confirmed state and the complete event are gone.
Existing rows are rewritten to match: a confirm now leads to completed, and the separate complete
transition is dropped, so its timestamp is lost.

Revision ID: e20f6d291cca
Revises: 33f4435e65f4
Create Date: 2026-12-01 22:10:53.426298

"""

from collections.abc import Sequence

from alembic import op

# revision identifiers, used by Alembic.
revision: str = 'e20f6d291cca'
down_revision: str | Sequence[str] | None = '33f4435e65f4'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade schema."""
    op.execute(
        "UPDATE transitions SET to_state = 'completed' WHERE event = 'confirm' AND to_state = 'sender_confirmed'"
    )
    op.execute("DELETE FROM transitions WHERE event = 'complete'")
    op.execute("UPDATE handoffs SET state = 'completed' WHERE state = 'sender_confirmed'")


def downgrade() -> None:
    """Downgrade schema."""
    # Splits each completing confirm back into confirm + complete, both at the confirm's time.
    op.execute(
        'INSERT INTO transitions (handoff_id, event, from_state, to_state, actor, created_at) '
        "SELECT handoff_id, 'complete', 'sender_confirmed', 'completed', actor, created_at "
        "FROM transitions WHERE event = 'confirm' AND to_state = 'completed'"
    )
    op.execute(
        "UPDATE transitions SET to_state = 'sender_confirmed' WHERE event = 'confirm' AND to_state = 'completed'"
    )
