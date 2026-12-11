import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "b3f8d1e6a204"
down_revision = "a9e4c7d2f150"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "job_facts",
        sa.Column("job_id", sa.UUID(), nullable=False),
        sa.Column("min_years", sa.SmallInteger(), nullable=True),
        sa.Column("level", sa.String(length=12), nullable=False),
        sa.Column("degree_required", sa.Boolean(), nullable=False),
        sa.Column("workplace", sa.String(length=10), nullable=False),
        sa.Column("remote_countries", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("evidence", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("invented", sa.SmallInteger(), nullable=False),
        sa.Column("model", sa.String(length=40), nullable=False),
        sa.Column("extracted_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["job_id"], ["jobs.id"], name="fk_job_facts_job_id", ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("job_id"),
    )


def downgrade() -> None:
    op.drop_table("job_facts")
