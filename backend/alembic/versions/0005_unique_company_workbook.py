"""ensure one workbook per company

Revision ID: 0005
Revises: 0004
"""
from typing import Sequence, Union

from alembic import op


revision: str = "0005"
down_revision: Union[str, Sequence[str], None] = "0004"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_unique_constraint(
        "unique_company_workbook",
        "workbooks",
        ["company_id"],
    )


def downgrade() -> None:
    op.drop_constraint("unique_company_workbook", "workbooks", type_="unique")
