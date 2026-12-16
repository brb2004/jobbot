import sqlalchemy as sa
from alembic import op

from app.db.views_db import OPEN_JOBS, RAISES

revision = "e8b4f2c6a913"
down_revision = "d5a2c8e1f407"
branch_labels = None
depends_on = None

def upgrade() -> None:
    op.add_column(
        "jobs", sa.Column("first_seen_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False)
    )
    op.execute(OPEN_JOBS)
    op.execute(RAISES)


def downgrade() -> None:
    op.execute("DROP VIEW feed_raises")
    op.execute("DROP VIEW feed_open_jobs")
    op.drop_column("jobs", "first_seen_at")
