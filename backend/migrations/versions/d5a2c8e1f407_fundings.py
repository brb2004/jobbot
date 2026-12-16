import sqlalchemy as sa
from alembic import op

revision = "d5a2c8e1f407"
down_revision = "c4e1a7b9d302"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "fundings",
        sa.Column("accession", sa.String(length=25), nullable=False),
        sa.Column("cik", sa.String(length=12), nullable=False),
        sa.Column("company", sa.String(length=200), nullable=False),
        sa.Column("industry", sa.String(length=60), nullable=True),
        sa.Column("raised", sa.BigInteger(), nullable=True),
        sa.Column("filed_on", sa.Date(), nullable=False),
        sa.Column("board", sa.String(length=100), nullable=True),
        sa.Column("probed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.PrimaryKeyConstraint("accession"),
    )
    op.create_index(op.f("ix_fundings_board"), "fundings", ["board"], unique=False)
    op.create_index(op.f("ix_fundings_filed_on"), "fundings", ["filed_on"], unique=False)


def downgrade() -> None:
    op.drop_index(op.f("ix_fundings_filed_on"), table_name="fundings")
    op.drop_index(op.f("ix_fundings_board"), table_name="fundings")
    op.drop_table("fundings")
