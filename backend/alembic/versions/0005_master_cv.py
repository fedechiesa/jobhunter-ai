"""Private local master CV and application draft versions. Preserve Sprint 3B."""

import sqlalchemy as sa

from alembic import op

revision = "0005_master_cv"
down_revision = "0004_application_tracker"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "master_cv",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=False),
        sa.Column("revision", sa.String(36), nullable=False, unique=True),
        sa.Column("pdf", sa.LargeBinary(), nullable=False),
        sa.Column("sha256", sa.String(64), nullable=False),
        sa.Column("extracted_text", sa.Text(), nullable=False),
        sa.Column("facts", sa.JSON(), nullable=False),
        sa.Column(
            "imported_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.Column(
            "updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.CheckConstraint("id = 1", name="ck_master_cv_single_user"),
    )
    op.create_table(
        "application_drafts",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "application_id", sa.Integer(), sa.ForeignKey("job_applications.id"), nullable=False
        ),
        sa.Column(
            "cv_revision", sa.String(36), sa.ForeignKey("master_cv.revision", ondelete="CASCADE")
        ),
        sa.Column("title", sa.String(200), nullable=False),
        sa.Column("body", sa.Text(), nullable=False),
        sa.Column("basis_hash", sa.String(64), nullable=False),
        sa.Column("approved_at", sa.DateTime(timezone=True)),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.Column(
            "updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
    )
    op.create_index(
        "ix_application_drafts_application_id", "application_drafts", ["application_id"]
    )
    op.create_index("ix_application_drafts_cv_revision", "application_drafts", ["cv_revision"])


def downgrade():
    op.drop_table("application_drafts")
    op.drop_table("master_cv")
