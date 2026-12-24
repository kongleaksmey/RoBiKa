"""add company and workbook Google metadata

Revision ID: 0004
Revises: 0003
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "0004"
down_revision: Union[str, Sequence[str], None] = "0003"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("companies", sa.Column("admin_email", sa.String(length=255), nullable=True))
    op.add_column("workbooks", sa.Column("company_id", sa.UUID(), nullable=True))
    op.add_column("workbooks", sa.Column("spreadsheet_url", sa.String(length=500), nullable=True))
    op.add_column("workbooks", sa.Column("admin_email", sa.String(length=255), nullable=True))
    op.alter_column("workbooks", "group_id", existing_type=sa.UUID(), nullable=True)
    op.create_foreign_key(
        "fk_workbooks_company_id",
        "workbooks",
        "companies",
        ["company_id"],
        ["id"],
        ondelete="CASCADE",
    )


def downgrade() -> None:
    op.drop_constraint("fk_workbooks_company_id", "workbooks", type_="foreignkey")
    op.alter_column("workbooks", "group_id", existing_type=sa.UUID(), nullable=False)
    op.drop_column("workbooks", "admin_email")
    op.drop_column("workbooks", "spreadsheet_url")
    op.drop_column("workbooks", "company_id")
    op.drop_column("companies", "admin_email")
