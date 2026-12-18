from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_
from src.models.group import TelegramGroup
from src.models.employee import Employee
from src.models.template import ReportTemplate, TemplateField
from src.models.report import Report
from src.schemas.report import ReportSubmissionSchema, ReportValidationResult

class ValidationEngine:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def validate_submission(self, payload: ReportSubmissionSchema) -> ReportValidationResult:
        # Tier 4: Group & Template Validation
        group_stmt = select(TelegramGroup).where(TelegramGroup.chat_id == payload.chat_id, TelegramGroup.is_active == True)
        group_res = await self.db.execute(group_stmt)
        group = group_res.scalar_one_or_none()

        if not group:
            return ReportValidationResult(
                is_valid=False,
                error_code="E007",
                error_message="Unknown or inactive Telegram group configured in RoBiKa."
            )

        # Employee Validation
        emp_stmt = select(Employee).where(
            Employee.telegram_user_id == payload.telegram_user_id,
            Employee.company_id == group.company_id,
            Employee.is_active == True
        )
        emp_res = await self.db.execute(emp_stmt)
        employee = emp_res.scalar_one_or_none()

        if not employee:
            return ReportValidationResult(
                is_valid=False,
                error_code="E005",
                error_message="Unknown or unregistered employee for this company."
            )

        # Active Template Validation
        tpl_stmt = select(ReportTemplate).where(
            ReportTemplate.company_id == group.company_id,
            ReportTemplate.is_active == True
        )
        tpl_res = await self.db.execute(tpl_stmt)
        template = tpl_res.scalar_one_or_none()

        if not template:
            return ReportValidationResult(
                is_valid=False,
                error_code="E001",
                error_message="No active report template configured for this company."
            )

        # Fetch Template Fields
        fields_stmt = select(TemplateField).where(TemplateField.template_id == template.id)
        fields_res = await self.db.execute(fields_stmt)
        template_fields = fields_res.scalars().all()

        field_definitions = {f.field_key: f for f in template_fields}

        # Tier 1 & 2: Format & Data Type Validation
        for f_key, f_def in field_definitions.items():
            if f_def.is_required and f_key not in payload.data:
                return ReportValidationResult(
                    is_valid=False,
                    error_code="E002",
                    field_name=f_key,
                    error_message=f"Missing required field: {f_def.field_label}"
                )

            if f_key in payload.data:
                val = payload.data[f_key]
                dtype = f_def.data_type

                if dtype == "decimal":
                    try:
                        dec_val = Decimal(str(val))
                        if dec_val < 0:
                            return ReportValidationResult(
                                is_valid=False,
                                error_code="E004",
                                field_name=f_key,
                                error_message=f"Value for {f_def.field_label} cannot be negative."
                            )
                    except (ValueError, InvalidOperation):
                        return ReportValidationResult(
                            is_valid=False,
                            error_code="E003",
                            field_name=f_key,
                            error_message=f"Invalid decimal format for {f_def.field_label}."
                        )
                elif dtype == "integer":
                    try:
                        int_val = int(val)
                        if int_val < 0:
                            return ReportValidationResult(
                                is_valid=False,
                                error_code="E004",
                                field_name=f_key,
                                error_message=f"Value for {f_def.field_label} cannot be negative."
                            )
                    except (ValueError, TypeError):
                        return ReportValidationResult(
                            is_valid=False,
                            error_code="E003",
                            field_name=f_key,
                            error_message=f"Invalid integer format for {f_def.field_label}."
                        )
                elif dtype == "date":
                    if isinstance(val, str):
                        try:
                            date.fromisoformat(val)
                        except ValueError:
                            return ReportValidationResult(
                                is_valid=False,
                                error_code="E003",
                                field_name=f_key,
                                error_message=f"Invalid ISO date format for {f_def.field_label}."
                            )

        # Tier 3: Business Rule Validation (Duplicate report check)
        dup_stmt = select(Report).where(
            Report.employee_id == employee.id,
            Report.report_date == payload.report_date
        )
        dup_res = await self.db.execute(dup_stmt)
        existing_report = dup_res.scalar_one_or_none()

        if existing_report:
            return ReportValidationResult(
                is_valid=False,
                error_code="E006",
                error_message="Duplicate report detected for this employee on the same date. Use /update to modify."
            )

        return ReportValidationResult(is_valid=True)
