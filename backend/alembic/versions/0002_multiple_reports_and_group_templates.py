"""allow multiple reports and group templates

Revision ID: 0002
Revises: 0001
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "0002"
down_revision: Union[str, Sequence[str], None] = "0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.drop_constraint("unique_employee_daily_report", "reports", type_="unique")
    op.add_column("report_templates", sa.Column("group_id", sa.UUID(), nullable=True))
    op.create_foreign_key(
        "fk_report_templates_group_id",
        "report_templates",
        "telegram_groups",
        ["group_id"],
        ["id"],
        ondelete="CASCADE",
    )


def downgrade() -> None:
    op.drop_constraint("fk_report_templates_group_id", "report_templates", type_="foreignkey")
    op.drop_column("report_templates", "group_id")
    op.create_unique_constraint(
        "unique_employee_daily_report",
        "reports",
        ["employee_id", "report_date"],
    )
