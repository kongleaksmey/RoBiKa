import asyncio
import logging
import os
from typing import List, Optional

from fastapi import Depends, FastAPI, Header, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from src.auth import require_telegram_admin
from src.bot.main_bot import create_bot_application
from src.database import get_db
from src.google_auth import GoogleCredentialsError
from src.models.company import Company
from src.models.employee import Employee
from src.models.group import TelegramGroup
from src.models.report import ExportLog, Report, ReportChangeLog
from src.models.template import ReportTemplate, TemplateField
from src.models.workbook import Workbook
from src.services.exporter import GoogleSheetsExporter
from telegram import Update

app = FastAPI(
    title="RoBiKa Backend API",
    description="Automated Telegram Employee Reporting & Data Pipeline",
    version="1.0.0",
)

logger = logging.getLogger("robika.webhook")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        origin.strip()
        for origin in os.getenv(
            "CORS_ORIGINS", "https://robika.vercel.app,http://localhost:3000"
        ).split(",")
        if origin.strip()
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize Telegram Bot Application
telegram_app = create_bot_application()


@app.on_event("startup")
async def startup_event():
    token = os.getenv("TELEGRAM_BOT_TOKEN", "")
    if not token:
        print("Telegram bot startup skipped: TELEGRAM_BOT_TOKEN is not configured")
        return
    await telegram_app.initialize()


@app.on_event("shutdown")
async def shutdown_event():
    token = os.getenv("TELEGRAM_BOT_TOKEN", "")
    if token:
        await telegram_app.shutdown()


class SheetChangeSchema(BaseModel):
    report_uuid: str
    field_name: str
    old_value: Optional[str] = None
    new_value: Optional[str] = None
    edited_by: Optional[str] = "Admin"


class TemplateFieldSchema(BaseModel):
    field_key: str
    field_label: str
    data_type: str
    is_required: bool = True


class GroupTemplateSchema(BaseModel):
    name: str = "Daily Report"
    fields: List[TemplateFieldSchema] = Field(default_factory=list)


class CompanyRegistrationSchema(BaseModel):
    name: str
    admin_email: str
    spreadsheet_id: str
    spreadsheet_url: Optional[str] = None


class SpreadsheetTestSchema(BaseModel):
    spreadsheet_id: str


class ExportRetrySchema(BaseModel):
    max_attempts: int = 5


@app.post("/api/v1/exports/retry")
async def retry_failed_exports(
    payload: ExportRetrySchema,
    db: AsyncSession = Depends(get_db),
):
    failed_result = await db.execute(
        select(ExportLog).where(ExportLog.status == "FAILED").order_by(ExportLog.exported_at.desc())
    )
    logs = failed_result.scalars().all()
    retried = 0
    succeeded = 0
    failed = 0
    for log in logs:
        attempts = log.retry_count or 0
        if attempts >= payload.max_attempts:
            continue
        log.retry_count = attempts + 1
        await db.commit()
        exporter = GoogleSheetsExporter(db)
        success = await exporter.sync_report_to_sheet(str(log.report_id))
        retried += 1
        if success:
            succeeded += 1
        else:
            failed += 1
    return {
        "retried": retried,
        "succeeded": succeeded,
        "failed": failed,
    }


@app.post("/api/v1/spreadsheets/test")
async def test_spreadsheet(
    payload: SpreadsheetTestSchema,
    db: AsyncSession = Depends(get_db),
    _admin=Depends(require_telegram_admin),
):
    try:
        exporter = GoogleSheetsExporter(db)
        result = await asyncio.to_thread(exporter.test_spreadsheet, payload.spreadsheet_id)
    except GoogleCredentialsError as exc:
        raise HTTPException(status_code=503, detail=str(exc))
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except Exception as exc:
        message = str(exc)
        if "403" in message or "permission" in message.lower():
            detail = (
                "Spreadsheet access denied. "
                "Share the spreadsheet with the service account as Editor."
            )
        elif "404" in message or "not found" in message.lower():
            detail = "Spreadsheet not found. Verify the Spreadsheet ID."
        elif "429" in message or "quota" in message.lower():
            detail = "Google API quota limit reached. Try again later."
        else:
            detail = "Google rejected the spreadsheet request."
        raise HTTPException(status_code=502, detail=detail)
    return {"connection": "ok", **result}


@app.get("/api/v1/companies")
async def list_companies(
    db: AsyncSession = Depends(get_db), _admin=Depends(require_telegram_admin)
):
    result = await db.execute(select(Company).order_by(Company.name))
    companies = result.scalars().all()
    return [
        {
            "id": str(company.id),
            "name": company.name,
            "admin_email": company.admin_email,
        }
        for company in companies
    ]


@app.post("/api/v1/companies")
async def register_company(
    payload: CompanyRegistrationSchema,
    db: AsyncSession = Depends(get_db),
    _admin=Depends(require_telegram_admin),
):
    existing_result = await db.execute(select(Company).where(Company.name == payload.name))
    company = existing_result.scalar_one_or_none()
    if not company:
        company = Company(name=payload.name, admin_email=payload.admin_email)
        db.add(company)
        await db.flush()
    else:
        company.admin_email = payload.admin_email
    workbook_result = await db.execute(select(Workbook).where(Workbook.company_id == company.id))
    workbook = workbook_result.scalar_one_or_none()
    if not workbook:
        workbook = Workbook(company_id=company.id, spreadsheet_id=payload.spreadsheet_id)
        db.add(workbook)
    else:
        workbook.spreadsheet_id = payload.spreadsheet_id
    workbook.admin_email = payload.admin_email
    workbook.spreadsheet_url = payload.spreadsheet_url or (
        f"https://docs.google.com/spreadsheets/d/{payload.spreadsheet_id}/edit"
    )
    await db.commit()
    await db.refresh(company)
    return {
        "id": str(company.id),
        "name": company.name,
        "admin_email": company.admin_email,
        "spreadsheet_id": payload.spreadsheet_id,
        "spreadsheet_url": workbook.spreadsheet_url,
    }


@app.get("/api/v1/admin/me")
async def admin_me(admin=Depends(require_telegram_admin)):
    return {
        "authenticated": True,
        "telegram_user_id": admin.get("id"),
        "legacy_api_key": admin.get("legacy_api_key", False),
        "first_name": admin.get("first_name"),
        "username": admin.get("username"),
    }


@app.get("/api/v1/reports")
async def list_reports(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Report).order_by(Report.created_at.desc()).limit(100))
    reports = result.scalars().all()
    output = []
    for report in reports:
        employee_result = await db.execute(
            select(Employee).where(Employee.id == report.employee_id)
        )
        employee = employee_result.scalar_one_or_none()
        output.append(
            {
                "id": str(report.id),
                "report_date": report.report_date.isoformat(),
                "data": report.data,
                "status": report.status,
                "created_at": report.created_at.isoformat() if report.created_at else None,
                "employee": employee.full_name if employee else None,
            }
        )
    return output


@app.get("/api/v1/change-logs")
async def list_change_logs(db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(ReportChangeLog).order_by(ReportChangeLog.created_at.desc()).limit(100)
    )
    logs = result.scalars().all()
    return [
        {
            "id": str(log.id),
            "report_uuid": str(log.report_uuid),
            "field_name": log.field_name,
            "old_value": log.old_value,
            "new_value": log.new_value,
            "edited_by": log.edited_by,
            "source": log.source,
            "status": log.status,
            "created_at": log.created_at.isoformat() if log.created_at else None,
        }
        for log in logs
    ]


@app.get("/api/v1/dashboard")
async def dashboard(db: AsyncSession = Depends(get_db)):
    reports_result = await db.execute(select(Report))
    reports = reports_result.scalars().all()
    exported = sum(report.status == "EXPORTED" for report in reports)
    return {
        "total_reports": len(reports),
        "exported_reports": exported,
        "pending_reports": len(reports) - exported,
    }


@app.get("/api/v1/groups")
async def list_groups(
    company_id: Optional[str] = None,
    db: AsyncSession = Depends(get_db),
    _admin=Depends(require_telegram_admin),
):
    query = select(TelegramGroup)
    if company_id:
        query = query.where(TelegramGroup.company_id == company_id)
    result = await db.execute(query.order_by(TelegramGroup.group_name))
    groups = result.scalars().all()
    output = []
    for group in groups:
        workbook_result = await db.execute(
            select(Workbook).where(Workbook.company_id == group.company_id)
        )
        workbook = workbook_result.scalar_one_or_none()
        output.append(
            {
                "chat_id": str(group.chat_id),
                "company_id": str(group.company_id),
                "group_name": group.group_name,
                "spreadsheet_id": workbook.spreadsheet_id if workbook else None,
                "sheet_name": workbook.sheet_name if workbook else None,
                "sheet_url": (
                    f"https://docs.google.com/spreadsheets/d/{workbook.spreadsheet_id}/edit"
                    if workbook
                    else None
                ),
            }
        )
    return output


@app.post("/api/v1/groups/{chat_id}/ensure-sheet")
async def ensure_group_sheet(
    chat_id: int,
    db: AsyncSession = Depends(get_db),
    _admin=Depends(require_telegram_admin),
):
    group_result = await db.execute(select(TelegramGroup).where(TelegramGroup.chat_id == chat_id))
    group = group_result.scalar_one_or_none()
    if not group:
        raise HTTPException(status_code=404, detail="Telegram group not found")

    workbook_result = await db.execute(
        select(Workbook).where(Workbook.company_id == group.company_id)
    )
    workbook = workbook_result.scalar_one_or_none()
    if not workbook:
        raise HTTPException(status_code=400, detail="No spreadsheet configured for this company.")
    try:
        exporter = GoogleSheetsExporter(db)
        result = await asyncio.to_thread(exporter.test_spreadsheet, workbook.spreadsheet_id)
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Could not access Google Sheet: {exc}")
    return {
        "spreadsheet_id": workbook.spreadsheet_id,
        "sheet_url": workbook.spreadsheet_url
        or f"https://docs.google.com/spreadsheets/d/{workbook.spreadsheet_id}/edit",
        "connection": "ok",
        "title": result["title"],
        "worksheets": result["worksheets"],
    }


@app.get("/api/v1/groups/{chat_id}/template")
async def get_group_template(
    chat_id: int,
    db: AsyncSession = Depends(get_db),
    _admin=Depends(require_telegram_admin),
):
    group_result = await db.execute(select(TelegramGroup).where(TelegramGroup.chat_id == chat_id))
    group = group_result.scalar_one_or_none()
    if not group:
        raise HTTPException(status_code=404, detail="Telegram group not found")
    template_result = await db.execute(
        select(ReportTemplate)
        .where(ReportTemplate.group_id == group.id, ReportTemplate.is_active.is_(True))
        .order_by(ReportTemplate.created_at.desc())
    )
    templates = template_result.scalars().all()
    if len(templates) > 1:
        raise HTTPException(
            status_code=409,
            detail="Configuration error: multiple active templates exist for this Telegram group.",
        )
    template = templates[0] if templates else None
    if not template:
        return {"name": "Daily Report", "fields": []}
    fields_result = await db.execute(
        select(TemplateField).where(TemplateField.template_id == template.id)
    )
    fields = fields_result.scalars().all()
    return {
        "name": template.name,
        "fields": [
            {
                "field_key": field.field_key,
                "field_label": field.field_label,
                "data_type": field.data_type,
                "is_required": field.is_required,
            }
            for field in fields
        ],
    }


@app.put("/api/v1/groups/{chat_id}/template")
async def put_group_template(
    chat_id: int,
    payload: GroupTemplateSchema,
    db: AsyncSession = Depends(get_db),
    _admin=Depends(require_telegram_admin),
):
    group_result = await db.execute(select(TelegramGroup).where(TelegramGroup.chat_id == chat_id))
    group = group_result.scalar_one_or_none()
    if not group:
        raise HTTPException(status_code=404, detail="Telegram group not found")

    active_result = await db.execute(
        select(ReportTemplate).where(
            ReportTemplate.group_id == group.id,
            ReportTemplate.is_active.is_(True),
        )
    )
    active_templates = active_result.scalars().all()
    version = 1
    for active_template in active_templates:
        active_template.is_active = False
        version = max(version, (active_template.version or 1) + 1)

    template = ReportTemplate(
        company_id=group.company_id,
        group_id=group.id,
        name=payload.name,
        version=version,
        is_active=True,
    )
    db.add(template)
    await db.flush()

    seen = set()
    for field in payload.fields:
        key = field.field_key.strip().lower().replace(" ", "_")
        if not key or key in seen:
            continue
        seen.add(key)
        db.add(
            TemplateField(
                template_id=template.id,
                field_key=key,
                field_label=field.field_label,
                data_type=field.data_type.lower(),
                is_required=field.is_required,
            )
        )
    await db.commit()
    exporter = GoogleSheetsExporter(db)
    sheet_header_sync = await exporter.sync_template_headers(group.id)
    template = await get_group_template(chat_id, db)
    template["sheet_header_sync"] = sheet_header_sync
    return template


@app.get("/")
async def root():
    return {"system": "RoBiKa API", "status": "active", "version": "1.0.0"}


@app.post("/api/v1/webhook/telegram")
async def telegram_webhook(request: Request):
    """
    Receives incoming webhook updates from Telegram and feeds them into python-telegram-bot.
    """
    try:
        data = await request.json()
        await telegram_app.initialize()
        update = Update.de_json(data, telegram_app.bot)
        await telegram_app.process_update(update)
        return {"status": "ok"}
    except Exception:
        logger.exception(
            "Telegram webhook processing failed update_id=%s",
            data.get("update_id") if "data" in locals() and isinstance(data, dict) else None,
        )
        return {"status": "error", "detail": "Telegram update could not be processed"}


@app.post("/api/v1/sheets/changes")
async def receive_sheet_change(
    payload: SheetChangeSchema,
    x_webhook_secret: Optional[str] = Header(None),
    db: AsyncSession = Depends(get_db),
):
    report_stmt = select(Report).where(Report.id == payload.report_uuid)
    report_res = await db.execute(report_stmt)
    report = report_res.scalar_one_or_none()

    if not report:
        raise HTTPException(status_code=404, detail="Report not found by UUID")

    protected_fields = ["report_date", "employee_id", "status", "id"]
    if payload.field_name in protected_fields:
        change_log = ReportChangeLog(
            report_uuid=report.id,
            field_name=payload.field_name,
            old_value=payload.old_value,
            new_value=payload.new_value,
            edited_by=payload.edited_by,
            source="GOOGLE_SHEETS",
            status="REJECTED",
        )
        db.add(change_log)
        await db.commit()
        raise HTTPException(
            status_code=403,
            detail=f"Field '{payload.field_name}' is protected against direct edits.",
        )

    current_data = dict(report.data or {})
    if payload.field_name in current_data:
        current_data[payload.field_name] = payload.new_value
        report.data = current_data

        change_log = ReportChangeLog(
            report_uuid=report.id,
            field_name=payload.field_name,
            old_value=payload.old_value,
            new_value=payload.new_value,
            edited_by=payload.edited_by,
            source="GOOGLE_SHEETS",
            status="SUCCESS",
        )
        db.add(change_log)
        await db.commit()
        return {
            "status": "success",
            "message": "Database updated successfully from Google Sheets edit.",
        }
    else:
        raise HTTPException(
            status_code=400,
            detail=f"Field '{payload.field_name}' does not exist in report payload.",
        )


if __name__ == "__main__":
    import uvicorn

    port = int(os.getenv("PORT", 8000))
    uvicorn.run("src.main:app", host="0.0.0.0", port=port, reload=True)
