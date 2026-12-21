"""Add personal applications and their audit trail."""

import sqlalchemy as sa

from alembic import op

revision = "0004_application_tracker"
down_revision = "0003_argentina_first"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "job_applications",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "job_id", sa.Integer(), sa.ForeignKey("job_postings.id"), nullable=False, unique=True
        ),
        sa.Column("opportunity_key", sa.String(64), unique=True),
        sa.Column("status", sa.String(20), server_default="saved", nullable=False),
        sa.Column("applied_on", sa.Date()),
        sa.Column("notes", sa.Text(), server_default="", nullable=False),
        sa.Column("next_action", sa.Text(), server_default="", nullable=False),
        sa.Column("next_action_on", sa.Date()),
        sa.Column("draft", sa.Text(), server_default="", nullable=False),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.Column(
            "updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.CheckConstraint(
            "status IN ('saved', 'review', 'ready', 'applied', 'interview', 'rejected', 'closed')",
            name="ck_application_status",
        ),
    )
    op.create_table(
        "application_events",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "application_id", sa.Integer(), sa.ForeignKey("job_applications.id"), nullable=False
        ),
        sa.Column("previous_status", sa.String(20)),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("changed_fields", sa.JSON(), nullable=False),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
    )
    op.create_index(
        "ix_application_events_application_id", "application_events", ["application_id"]
    )


def downgrade():
    op.drop_table("application_events")
    op.drop_table("job_applications")
