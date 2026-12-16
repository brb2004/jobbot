from alembic import op

from app.db.views_db import AGENCY_SIGNALS

revision = "a3c7e5d9f042"
down_revision = "e8b4f2c6a913"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(AGENCY_SIGNALS)


def downgrade() -> None:
    op.execute("DROP VIEW feed_agency_signals")
