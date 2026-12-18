from fastapi import FastAPI, Depends, HTTPException, Header, Request, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel
from typing import Optional
from src.database import get_db
from src.schemas.report import ReportSubmissionSchema
from src.services.validator import ValidationEngine
from src.services.exporter import GoogleSheetsExporter
from src.models.report import Report, ReportChangeLog
from src.models.employee import Employee

app = FastAPI(
    title="RoBiKa Backend API",
    description="Automated Telegram Employee Reporting & Data Pipeline",
    version="1.0.0"
)

class SheetChangeSchema(BaseModel):
    report_uuid: str
    field_name: str
    old_value: Optional[str] = None
    new_value: Optional[str] = None
    edited_by: Optional[str] = "Admin"

@app.get("/")
async def root():
    return {"system": "RoBiKa API", "status": "active", "version": "1.0.0"}

@app.post("/api/v1/webhook/telegram")
async def telegram_webhook(
    request: Request,
    x_telegram_bot_api_secret_token: Optional[str] = Header(None),
    db: AsyncSession = Depends(get_db)
):
    # Optional secret token verification
    payload = await request.json()

    # Process incoming message/update from Telegram
    # In a full deployment, this passes updates to python-telegram-bot application
    return {"status": "received"}

@app.post("/api/v1/sheets/changes")
async def receive_sheet_change(
    payload: SheetChangeSchema,
    x_webhook_secret: Optional[str] = Header(None),
    db: AsyncSession = Depends(get_db)
):
    # 1. Authenticate webhook secret
    # if x_webhook_secret != os.getenv("WEBHOOK_SECRET"): raise HTTPException(401)

    # 2. Find report by UUID
    report_stmt = select(Report).where(Report.id == payload.report_uuid)
    report_res = await db.execute(report_stmt)
    report = report_res.scalar_one_or_none()

    if not report:
        raise HTTPException(status_code=404, detail="Report not found by UUID")

    # 3. Check protected fields
    protected_fields = ["report_date", "employee_id", "status", "id"]
    if payload.field_name in protected_fields:
        # Log rejected change
        change_log = ReportChangeLog(
            report_uuid=report.id,
            field_name=payload.field_name,
            old_value=payload.old_value,
            new_value=payload.new_value,
            edited_by=payload.edited_by,
            source="GOOGLE_SHEETS",
            status="REJECTED"
        )
        db.add(change_log)
        await db.commit()
        raise HTTPException(status_code=403, detail=f"Field '{payload.field_name}' is protected against direct edits.")

    # 4. Update JSONB data payload
    current_data = dict(report.data or {})
    if payload.field_name in current_data:
        current_data[payload.field_name] = payload.new_value
        report.data = current_data

        # 5. Record successful change log
        change_log = ReportChangeLog(
            report_uuid=report.id,
            field_name=payload.field_name,
            old_value=payload.old_value,
            new_value=payload.new_value,
            edited_by=payload.edited_by,
            source="GOOGLE_SHEETS",
            status="SUCCESS"
        )
        db.add(change_log)
        await db.commit()
        return {"status": "success", "message": "Database updated successfully from Google Sheets edit."}
    else:
        raise HTTPException(status_code=400, detail=f"Field '{payload.field_name}' does not exist in report payload.")
