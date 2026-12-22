"""Operational preferences, additive CV library, and complete application states."""

import sqlalchemy as sa

from alembic import op

revision = "0006_operational_release"
down_revision = "0005_master_cv"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "operation_settings",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=False),
        sa.Column("auto_sync", sa.Boolean(), server_default="true", nullable=False),
        sa.Column("interval_seconds", sa.Integer(), server_default="3600", nullable=False),
        sa.Column("last_reviewed_at", sa.DateTime(timezone=True)),
        sa.CheckConstraint("id = 1", name="ck_operations_single_user"),
        sa.CheckConstraint("interval_seconds BETWEEN 60 AND 604800", name="ck_operations_interval"),
    )
    op.drop_constraint("ck_master_cv_single_user", "master_cv", type_="check")
    op.create_check_constraint("ck_master_cv_positive_id", "master_cv", "id > 0")
    op.add_column(
        "master_cv",
        sa.Column("label", sa.String(100), server_default="CV principal", nullable=False),
    )
    op.add_column(
        "master_cv", sa.Column("language", sa.String(10), server_default="unknown", nullable=False)
    )
    op.add_column("job_applications", sa.Column("cv_id", sa.Integer()))
    op.create_foreign_key(
        "fk_application_cv", "job_applications", "master_cv", ["cv_id"], ["id"], ondelete="SET NULL"
    )
    op.drop_constraint("ck_application_status", "job_applications", type_="check")
    op.create_check_constraint(
        "ck_application_status",
        "job_applications",
        "status IN ('new', 'saved', 'review', 'ready', 'applied', "
        "'interview', 'rejected', 'closed', 'offer')",
    )


def downgrade():
    # Never silently discard extra documents or new tracking states on rollback.
    connection = op.get_bind()
    if connection.scalar(
        sa.text(
            "SELECT EXISTS (SELECT 1 FROM master_cv WHERE id <> 1) OR EXISTS "
            "(SELECT 1 FROM job_applications WHERE status IN ('new', 'offer'))"
        )
    ):
        raise RuntimeError(
            "Export additional CVs and resolve new application states before rollback"
        )
    op.drop_constraint("ck_application_status", "job_applications", type_="check")
    op.create_check_constraint(
        "ck_application_status",
        "job_applications",
        "status IN ('saved', 'review', 'ready', 'applied', 'interview', 'rejected', 'closed')",
    )
    op.drop_constraint("fk_application_cv", "job_applications", type_="foreignkey")
    op.drop_column("job_applications", "cv_id")
    op.drop_column("master_cv", "language")
    op.drop_column("master_cv", "label")
    op.drop_constraint("ck_master_cv_positive_id", "master_cv", type_="check")
    op.create_check_constraint("ck_master_cv_single_user", "master_cv", "id = 1")
    op.drop_table("operation_settings")
