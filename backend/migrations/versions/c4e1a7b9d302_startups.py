import sqlalchemy as sa
from alembic import op

revision = "c4e1a7b9d302"
down_revision = "b3f8d1e6a204"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "startups",
        sa.Column("board", sa.String(length=100), nullable=False),
        sa.Column("name", sa.String(length=200), nullable=False),
        sa.Column("batch", sa.String(length=12), nullable=True),
        sa.Column("team_size", sa.SmallInteger(), nullable=True),
        sa.Column("one_liner", sa.String(length=300), nullable=True),
        sa.Column("yc_slug", sa.String(length=100), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.PrimaryKeyConstraint("board"),
    )


def downgrade() -> None:
    op.drop_table("startups")
