"""diagnose and enforce template integrity

Revision ID: 0007
Revises: 0006
"""
from typing import Sequence, Union

from alembic import op


revision: str = "0007"
down_revision: Union[str, Sequence[str], None] = "0006"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        """
        DO $$
        BEGIN
            IF EXISTS (
                SELECT group_id
                FROM report_templates
                WHERE is_active = TRUE AND group_id IS NOT NULL
                GROUP BY group_id
                HAVING COUNT(*) > 1
            ) THEN
                RAISE EXCEPTION 'Duplicate active templates exist for one or more Telegram groups';
            END IF;
        END $$;
        """
    )
    op.execute(
        """
        DO $$
        BEGIN
            IF EXISTS (
                SELECT company_id
                FROM report_templates
                WHERE is_active = TRUE AND group_id IS NULL
                GROUP BY company_id
                HAVING COUNT(*) > 1
            ) THEN
                RAISE EXCEPTION 'Duplicate active company templates exist';
            END IF;
        END $$;
        """
    )
    op.execute(
        """
        DO $$
        BEGIN
            IF EXISTS (
                SELECT template_id, field_key
                FROM template_fields
                GROUP BY template_id, field_key
                HAVING COUNT(*) > 1
            ) THEN
                RAISE EXCEPTION 'Duplicate template fields exist';
            END IF;
        END $$;
        """
    )
    op.create_index(
        "uq_active_template_per_group",
        "report_templates",
        ["group_id"],
        unique=True,
        postgresql_where="is_active = TRUE AND group_id IS NOT NULL",
    )
    op.create_index(
        "uq_active_company_template",
        "report_templates",
        ["company_id"],
        unique=True,
        postgresql_where="is_active = TRUE AND group_id IS NULL",
    )
    op.create_unique_constraint(
        "uq_template_field_key",
        "template_fields",
        ["template_id", "field_key"],
    )


def downgrade() -> None:
    op.drop_constraint("uq_template_field_key", "template_fields", type_="unique")
    op.drop_index("uq_active_company_template", table_name="report_templates")
    op.drop_index("uq_active_template_per_group", table_name="report_templates")
