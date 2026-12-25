from datetime import date
from typing import Any, Dict, Optional

from pydantic import BaseModel, Field


class ReportSubmissionSchema(BaseModel):
    chat_id: int = Field(..., description="Telegram chat ID of the group")
    telegram_user_id: int = Field(..., description="Telegram user ID of the sender")
    report_date: date = Field(..., description="Date of the report (ISO format)")
    data: Dict[str, Any] = Field(
        ...,
        description="Dynamic key-value metric payload (e.g. sales, customers, expenses, problems)",
    )


class ReportValidationResult(BaseModel):
    is_valid: bool
    error_code: Optional[str] = None
    field_name: Optional[str] = None
    error_message: Optional[str] = None
