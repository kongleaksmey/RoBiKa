import os
import json
import gspread
from google.oauth2.service_account import Credentials
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from src.models.report import Report, ExportLog
from src.models.workbook import Workbook
from src.models.group import TelegramGroup
from src.models.template import ReportTemplate, TemplateField

class GoogleSheetsExporter:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.creds_file = os.getenv("GOOGLE_SERVICE_ACCOUNT_FILE")
        self.creds_json = os.getenv("GOOGLE_SERVICE_ACCOUNT_JSON")
        self.scopes = [
            "https://www.googleapis.com/auth/spreadsheets",
            "https://www.googleapis.com/auth/drive",
        ]

    def _get_client(self):
        if self.creds_json:
            creds = Credentials.from_service_account_info(
                json.loads(self.creds_json),
                scopes=self.scopes,
            )
        elif self.creds_file and os.path.exists(self.creds_file):
            creds = Credentials.from_service_account_file(
                self.creds_file,
                scopes=self.scopes,
            )
        else:
            raise FileNotFoundError(
                "Set GOOGLE_SERVICE_ACCOUNT_JSON or GOOGLE_SERVICE_ACCOUNT_FILE "
                "for Google Sheets authentication."
            )
        return gspread.authorize(creds)

    def test_spreadsheet(self, spreadsheet_id: str):
        if not spreadsheet_id:
            raise ValueError("Spreadsheet ID is required.")
        client = self._get_client()
        spreadsheet = client.open_by_key(spreadsheet_id)
        return {
            "title": spreadsheet.title,
            "worksheets": [worksheet.title for worksheet in spreadsheet.worksheets()],
        }

    async def sync_template_headers(self, group_id) -> bool:
        group_stmt = select(TelegramGroup).where(TelegramGroup.id == group_id)
        group_result = await self.db.execute(group_stmt)
        group = group_result.scalar_one_or_none()
        if not group:
            return False
        workbook_stmt = select(Workbook).where(Workbook.company_id == group.company_id)
        workbook_result = await self.db.execute(workbook_stmt)
        workbook = workbook_result.scalar_one_or_none()
        if not workbook:
            return False

        template_stmt = select(ReportTemplate).where(
            ReportTemplate.group_id == group_id,
            ReportTemplate.is_active == True,
        )
        template_result = await self.db.execute(template_stmt)
        template = template_result.scalars().first()
        if not template:
            return False

        fields_stmt = select(TemplateField).where(TemplateField.template_id == template.id)
        fields_result = await self.db.execute(fields_stmt)
        fields = fields_result.scalars().all()

        try:
            client = self._get_client()
            spreadsheet = client.open_by_key(workbook.spreadsheet_id)
            worksheet_name = group.group_name.replace("/", " ").strip()[:100] or "Reports"
            try:
                worksheet = spreadsheet.worksheet(worksheet_name)
            except gspread.exceptions.WorksheetNotFound:
                worksheet = spreadsheet.add_worksheet(title=worksheet_name, rows=1000, cols=30)
            headers = ["Report UUID", "Report Date", "Employee ID"] + [
                field.field_key for field in fields
            ]
            worksheet.update("A1", [headers])
            return True
        except Exception as e:
            print(f"Error syncing template headers: {e}")
            return False

    async def sync_report_to_sheet(self, report_id: str) -> bool:
        # Fetch report with relations
        report_stmt = select(Report).where(Report.id == report_id)
        report_res = await self.db.execute(report_stmt)
        report = report_res.scalar_one_or_none()

        if not report:
            return False

        group_stmt = select(TelegramGroup).where(TelegramGroup.id == report.group_id)
        group_result = await self.db.execute(group_stmt)
        group = group_result.scalar_one_or_none()
        if not group:
            return False

        wb_stmt = select(Workbook).where(Workbook.company_id == group.company_id)
        wb_res = await self.db.execute(wb_stmt)
        workbook_cfg = wb_res.scalar_one_or_none()

        if not workbook_cfg:
            return False

        # Fetch Template Fields for dynamic headers
        tpl_stmt = select(TemplateField).where(TemplateField.template_id == report.template_id)
        tpl_res = await self.db.execute(tpl_stmt)
        template_fields = tpl_res.scalars().all()

        try:
            client = self._get_client()
            sh = client.open_by_key(workbook_cfg.spreadsheet_id)
            worksheet_name = group.group_name.replace("/", " ").strip()[:100] or "Reports"
            try:
                worksheet = sh.worksheet(worksheet_name)
            except gspread.exceptions.WorksheetNotFound:
                worksheet = sh.add_worksheet(title=worksheet_name, rows=1000, cols=30)

            # Dynamic Header Reconciliation (Row 1)
            header_row = worksheet.row_values(1)
            expected_headers = ["Report UUID", "Report Date", "Employee ID"] + [f.field_key for f in template_fields]

            if not header_row or header_row[0] != "Report UUID":
                # Initialize headers if empty or missing
                worksheet.update('A1', [expected_headers])
                header_row = expected_headers
            else:
                # Check for new fields added by admin and auto-append them to header row
                updated = False
                for eh in expected_headers:
                    if eh not in header_row:
                        header_row.append(eh)
                        updated = True
                if updated:
                    worksheet.update('A1', [header_row])

            # Construct row data dynamically based on header order
            report_data = report.data or {}
            row_values_map = {
                "Report UUID": str(report.id),
                "Report Date": str(report.report_date),
                "Employee ID": str(report.employee_id)
            }
            for k, v in report_data.items():
                row_values_map[k] = v

            row_to_insert = [row_values_map.get(h, "") for h in header_row]

            # Check if Report UUID already exists in sheet for idempotent upsert
            cell = worksheet.find(str(report.id))
            if cell:
                # Update existing row
                worksheet.update(f"A{cell.row}", [row_to_insert])
            else:
                # Append new row
                worksheet.append_row(row_to_insert, value_input_option="USER_ENTERED")

            # Update report status
            report.status = "EXPORTED"

            # Log success
            export_log = ExportLog(
                report_id=report.id,
                spreadsheet_id=workbook_cfg.spreadsheet_id,
                status="SUCCESS"
            )
            self.db.add(export_log)
            await self.db.commit()
            return True

        except Exception as e:
            # Log failure
            export_log = ExportLog(
                report_id=report.id,
                spreadsheet_id=workbook_cfg.spreadsheet_id,
                status="FAILED",
                error_details=str(e)
            )
            self.db.add(export_log)
            await self.db.commit()
            return False
