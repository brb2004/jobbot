import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "a9e4c7d2f150"
down_revision = "f7d2b9a4c618"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "issues",
        sa.Column("id", sa.BigInteger(), autoincrement=False, nullable=False),
        sa.Column("repo", sa.String(length=140), nullable=False),
        sa.Column("number", sa.Integer(), nullable=False),
        sa.Column("title", sa.Text(), nullable=False),
        sa.Column("url", sa.Text(), nullable=False),
        sa.Column("labels", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("skills", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("core", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("language", sa.String(length=60), nullable=True),
        sa.Column("stars", sa.Integer(), nullable=False),
        sa.Column("comments", sa.Integer(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("seen_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_issues_repo"), "issues", ["repo"])
    op.create_index(op.f("ix_issues_seen_at"), "issues", ["seen_at"])


def downgrade() -> None:
    op.drop_index(op.f("ix_issues_seen_at"), table_name="issues")
    op.drop_index(op.f("ix_issues_repo"), table_name="issues")
    op.drop_table("issues")
