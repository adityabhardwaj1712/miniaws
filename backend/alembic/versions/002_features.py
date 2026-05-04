"""
Migration 002 — Add anomalies, teams, RBAC, runbooks, vault, audit_logs tables.

Revision ID: 002_features
Revises: 001_initial
"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = "002_features"
down_revision: Union[str, None] = "001_initial"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # ── Anomalies ──
    op.create_table(
        "anomalies",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("server_id", sa.Integer(), sa.ForeignKey("servers.id", ondelete="CASCADE"), index=True),
        sa.Column("metric", sa.String(20)),
        sa.Column("timestamp", sa.DateTime(timezone=True), index=True),
        sa.Column("value", sa.Float()),
        sa.Column("expected_value", sa.Float()),
        sa.Column("lower_bound", sa.Float()),
        sa.Column("upper_bound", sa.Float()),
        sa.Column("severity", sa.String(20)),
        sa.Column("confidence_score", sa.Float(), server_default="0"),
        sa.Column("is_resolved", sa.Boolean(), server_default=sa.false()),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )

    # ── Teams ──
    op.create_table(
        "teams",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("slug", sa.String(255), unique=True, index=True),
        sa.Column("owner_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE")),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_table(
        "team_members",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("team_id", sa.Integer(), sa.ForeignKey("teams.id", ondelete="CASCADE"), index=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), index=True),
        sa.Column("role", sa.String(20), server_default="member"),
        sa.Column("joined_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.UniqueConstraint("team_id", "user_id"),
    )
    op.create_table(
        "team_servers",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("team_id", sa.Integer(), sa.ForeignKey("teams.id", ondelete="CASCADE"), index=True),
        sa.Column("server_id", sa.Integer(), sa.ForeignKey("servers.id", ondelete="CASCADE"), index=True),
        sa.UniqueConstraint("team_id", "server_id"),
    )

    # ── Runbooks ──
    op.create_table(
        "runbooks",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE")),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("trigger_type", sa.String(20), server_default="manual"),
        sa.Column("trigger_config", sa.JSON(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_table(
        "runbook_steps",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("runbook_id", sa.Integer(), sa.ForeignKey("runbooks.id", ondelete="CASCADE"), index=True),
        sa.Column("order", sa.Integer()),
        sa.Column("step_type", sa.String(20)),
        sa.Column("config", sa.JSON(), nullable=True),
    )
    op.create_table(
        "runbook_executions",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("runbook_id", sa.Integer(), sa.ForeignKey("runbooks.id", ondelete="CASCADE"), index=True),
        sa.Column("triggered_by", sa.String(50)),
        sa.Column("status", sa.String(20), server_default="running"),
        sa.Column("started_at", sa.DateTime(timezone=True)),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("context", sa.JSON(), nullable=True),
    )
    op.create_table(
        "runbook_step_logs",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("execution_id", sa.Integer(), sa.ForeignKey("runbook_executions.id", ondelete="CASCADE"), index=True),
        sa.Column("step_id", sa.Integer(), sa.ForeignKey("runbook_steps.id", ondelete="CASCADE")),
        sa.Column("status", sa.String(20), server_default="pending"),
        sa.Column("output", sa.Text(), nullable=True),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
    )

    # ── Vault ──
    op.create_table(
        "vaults",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("team_id", sa.Integer(), sa.ForeignKey("teams.id", ondelete="CASCADE"), nullable=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE")),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_table(
        "secrets",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("vault_id", sa.Integer(), sa.ForeignKey("vaults.id", ondelete="CASCADE"), index=True),
        sa.Column("key", sa.String(255), nullable=False, index=True),
        sa.Column("value_encrypted", sa.Text(), nullable=False),
        sa.Column("version", sa.Integer(), server_default="1"),
        sa.Column("created_by", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE")),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_table(
        "secret_versions",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("secret_id", sa.Integer(), sa.ForeignKey("secrets.id", ondelete="CASCADE"), index=True),
        sa.Column("value_encrypted", sa.Text(), nullable=False),
        sa.Column("version", sa.Integer()),
        sa.Column("created_by", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE")),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )

    # ── Audit Logs ──
    op.create_table(
        "audit_logs",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), nullable=True, index=True),
        sa.Column("team_id", sa.Integer(), nullable=True),
        sa.Column("action", sa.String(20)),
        sa.Column("resource_type", sa.String(50), index=True),
        sa.Column("resource_id", sa.Integer(), nullable=True),
        sa.Column("ip_address", sa.String(45), nullable=True),
        sa.Column("user_agent", sa.String(500), nullable=True),
        sa.Column("request_id", sa.String(36), nullable=True),
        sa.Column("changes", sa.JSON(), nullable=True),
        sa.Column("timestamp", sa.DateTime(timezone=True), server_default=sa.func.now(), index=True),
    )


def downgrade() -> None:
    op.drop_table("audit_logs")
    op.drop_table("secret_versions")
    op.drop_table("secrets")
    op.drop_table("vaults")
    op.drop_table("runbook_step_logs")
    op.drop_table("runbook_executions")
    op.drop_table("runbook_steps")
    op.drop_table("runbooks")
    op.drop_table("team_servers")
    op.drop_table("team_members")
    op.drop_table("teams")
    op.drop_table("anomalies")
