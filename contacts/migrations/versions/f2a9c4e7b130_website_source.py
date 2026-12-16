import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "f2a9c4e7b130"
down_revision = "e1c0a7d3b911"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("companies", sa.Column("emails", postgresql.JSONB(astext_type=sa.Text()), server_default="[]", nullable=False))
    op.add_column("companies", sa.Column("topics", postgresql.JSONB(astext_type=sa.Text()), server_default="{}", nullable=False))
    op.add_column("companies", sa.Column("website_read_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column("people", sa.Column("profile_url", sa.String(length=300), nullable=True))


def downgrade() -> None:
    op.drop_column("people", "profile_url")
    op.drop_column("companies", "website_read_at")
    op.drop_column("companies", "topics")
    op.drop_column("companies", "emails")
