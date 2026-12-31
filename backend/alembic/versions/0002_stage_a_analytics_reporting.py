"""Add Stage A analytics & reporting tables: cohorts, enrollment_forecasts, saved_reports, report_schedules.

Revision ID: 0002_stage_a_analytics
Revises: 0001_initial_schema
Create Date: 2026-12-31

Non-destructive additive migration compatible with PostgreSQL 16 and SQLite.
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0002_stage_a_analytics"
down_revision: Union[str, None] = "0001_initial_schema"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "cohorts",
        sa.Column("id", sa.Integer(), primary_key=True, index=True),
        sa.Column("name", sa.String(150), nullable=False, unique=True),
        sa.Column("code", sa.String(40), nullable=False, unique=True),
        sa.Column("cycle_id", sa.Integer(), sa.ForeignKey("admission_cycles.id", ondelete="SET NULL"), nullable=True),
        sa.Column("academic_year", sa.String(20), nullable=False),
        sa.Column("target_applications", sa.Integer(), nullable=False, server_default="100"),
        sa.Column("target_enrollments", sa.Integer(), nullable=False, server_default="40"),
        sa.Column("target_yield_pct", sa.Float(), nullable=False, server_default="40"),
        sa.Column("budget_allocation", sa.Numeric(14, 2), nullable=False, server_default="0"),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_cohorts_code", "cohorts", ["code"], unique=True)
    op.create_index("ix_cohorts_academic_year", "cohorts", ["academic_year"])
    op.create_index("ix_cohorts_cycle_id", "cohorts", ["cycle_id"])

    op.create_table(
        "enrollment_forecasts",
        sa.Column("id", sa.Integer(), primary_key=True, index=True),
        sa.Column("program_id", sa.Integer(), sa.ForeignKey("programs.id", ondelete="SET NULL"), nullable=True),
        sa.Column("cycle_id", sa.Integer(), sa.ForeignKey("admission_cycles.id", ondelete="SET NULL"), nullable=True),
        sa.Column("created_by_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("name", sa.String(180), nullable=False),
        sa.Column("model_name", sa.String(120), nullable=False, server_default="Institutional Yield Forecast v1 (Advisory)"),
        sa.Column("projected_applications", sa.Integer(), nullable=False),
        sa.Column("projected_accepted", sa.Integer(), nullable=False),
        sa.Column("projected_enrolled", sa.Integer(), nullable=False),
        sa.Column("projected_yield_pct", sa.Float(), nullable=False),
        sa.Column("projected_gross_tuition", sa.Numeric(14, 2), nullable=False, server_default="0"),
        sa.Column("projected_aid_cost", sa.Numeric(14, 2), nullable=False, server_default="0"),
        sa.Column("projected_net_tuition", sa.Numeric(14, 2), nullable=False, server_default="0"),
        sa.Column("assumptions", sa.JSON(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_enrollment_forecasts_program_cycle", "enrollment_forecasts", ["program_id", "cycle_id"])

    op.create_table(
        "saved_reports",
        sa.Column("id", sa.Integer(), primary_key=True, index=True),
        sa.Column("owner_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("name", sa.String(180), nullable=False),
        sa.Column("report_type", sa.String(64), nullable=False, server_default="EXECUTIVE"),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("filters", sa.JSON(), nullable=True),
        sa.Column("is_shared", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("last_run_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_saved_reports_owner_shared", "saved_reports", ["owner_id", "is_shared"])
    op.create_index("ix_saved_reports_report_type", "saved_reports", ["report_type"])

    op.create_table(
        "report_schedules",
        sa.Column("id", sa.Integer(), primary_key=True, index=True),
        sa.Column("saved_report_id", sa.Integer(), sa.ForeignKey("saved_reports.id", ondelete="CASCADE"), nullable=False),
        sa.Column("created_by_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("frequency", sa.String(32), nullable=False, server_default="WEEKLY"),
        sa.Column("export_format", sa.String(16), nullable=False, server_default="CSV"),
        sa.Column("recipients", sa.JSON(), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("next_run_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("last_status", sa.String(32), nullable=False, server_default="SCHEDULED"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_report_schedules_saved_report_id", "report_schedules", ["saved_report_id"])
    op.create_index("ix_report_schedules_active_next", "report_schedules", ["is_active", "next_run_at"])


def downgrade() -> None:
    op.drop_table("report_schedules")
    op.drop_table("saved_reports")
    op.drop_table("enrollment_forecasts")
    op.drop_table("cohorts")
