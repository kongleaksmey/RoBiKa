import os
from fastapi import FastAPI, Depends, HTTPException, Header, Request, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel
from typing import Optional
from telegram import Update
from src.database import get_db
from src.schemas.report import ReportSubmissionSchema
from src.services.validator import ValidationEngine
from src.services.exporter import GoogleSheetsExporter
from src.models.report import Report, ReportChangeLog
from src.models.employee import Employee
from src.bot.main_bot import create_bot_application

app = FastAPI(
    title="RoBiKa Backend API",
    description="Automated Telegram Employee Reporting & Data Pipeline",
    version="1.0.0"
)

# Initialize Telegram Bot Application
telegram_app = create_bot_application()

@app.on_event("startup")
async def startup_event():
    await telegram_app.initialize()

@app.on_event("shutdown")
async def shutdown_event():
    await telegram_app.shutdown()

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
async def telegram_webhook(request: Request):
    """
    Receives incoming webhook updates from Telegram and feeds them into python-telegram-bot.
    """
    try:
        data = await request.json()
        update = Update.de_json(data, telegram_app.bot)
        await telegram_app.process_update(update)
        return {"status": "ok"}
    except Exception as e:
        print(f"Error processing webhook update: {e}")
        return {"status": "error", "detail": str(e)}

@app.post("/api/v1/sheets/changes")
async def receive_sheet_change(
    payload: SheetChangeSchema,
    x_webhook_secret: Optional[str] = Header(None),
    db: AsyncSession = Depends(get_db)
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
            status="REJECTED"
        )
        db.add(change_log)
        await db.commit()
        raise HTTPException(status_code=403, detail=f"Field '{payload.field_name}' is protected against direct edits.")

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
            status="SUCCESS"
        )
        db.add(change_log)
        await db.commit()
        return {"status": "success", "message": "Database updated successfully from Google Sheets edit."}
    else:
        raise HTTPException(status_code=400, detail=f"Field '{payload.field_name}' does not exist in report payload.")

if __name__ == "__main__":
    import uvicorn
    port = int(os.getenv("PORT", 8000))
    uvicorn.run("src.main:app", host="0.0.0.0", port=port, reload=True)
