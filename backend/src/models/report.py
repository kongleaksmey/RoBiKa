import uuid

from sqlalchemy import Column, Date, DateTime, ForeignKey, Integer, String, text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import relationship
from src.database import Base


class Report(Base):
    __tablename__ = "reports"

    id = Column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        server_default=text("gen_random_uuid()"),
    )
    group_id = Column(
        UUID(as_uuid=True), ForeignKey("telegram_groups.id", ondelete="CASCADE"), nullable=False
    )
    employee_id = Column(
        UUID(as_uuid=True), ForeignKey("employees.id", ondelete="CASCADE"), nullable=False
    )
    template_id = Column(
        UUID(as_uuid=True), ForeignKey("report_templates.id", ondelete="CASCADE"), nullable=False
    )
    report_date = Column(Date, nullable=False)
    data = Column(JSONB, nullable=False)
    status = Column(String(50), nullable=False, server_default=text("'PENDING'"))
    created_at = Column(DateTime(timezone=True), server_default=text("CURRENT_TIMESTAMP"))
    updated_at = Column(
        DateTime(timezone=True),
        server_default=text("CURRENT_TIMESTAMP"),
        onupdate=text("CURRENT_TIMESTAMP"),
    )

    group = relationship("TelegramGroup", back_populates="reports")
    employee = relationship("Employee", back_populates="reports")
    template = relationship("ReportTemplate", back_populates="reports")
    validation_errors = relationship(
        "ValidationError", back_populates="report", cascade="all, delete-orphan"
    )
    export_logs = relationship("ExportLog", back_populates="report", cascade="all, delete-orphan")
    change_logs = relationship(
        "ReportChangeLog", back_populates="report", cascade="all, delete-orphan"
    )


class ValidationError(Base):
    __tablename__ = "validation_errors"

    id = Column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        server_default=text("gen_random_uuid()"),
    )
    report_id = Column(
        UUID(as_uuid=True), ForeignKey("reports.id", ondelete="CASCADE"), nullable=False
    )
    error_code = Column(String(10), nullable=False)
    field_name = Column(String(50), nullable=True)
    error_message = Column(String, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=text("CURRENT_TIMESTAMP"))

    report = relationship("Report", back_populates="validation_errors")


class ExportLog(Base):
    __tablename__ = "export_logs"

    id = Column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        server_default=text("gen_random_uuid()"),
    )
    report_id = Column(
        UUID(as_uuid=True), ForeignKey("reports.id", ondelete="CASCADE"), nullable=False
    )
    spreadsheet_id = Column(String(255), nullable=False)
    status = Column(String(50), nullable=False)  # SUCCESS, FAILED, PENDING_RETRY
    retry_count = Column(Integer, server_default=text("0"))
    error_details = Column(String, nullable=True)
    exported_at = Column(DateTime(timezone=True), server_default=text("CURRENT_TIMESTAMP"))

    report = relationship("Report", back_populates="export_logs")


class ReportChangeLog(Base):
    __tablename__ = "report_change_logs"

    id = Column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        server_default=text("gen_random_uuid()"),
    )
    report_uuid = Column(
        UUID(as_uuid=True), ForeignKey("reports.id", ondelete="CASCADE"), nullable=False
    )
    field_name = Column(String(50), nullable=False)
    old_value = Column(String, nullable=True)
    new_value = Column(String, nullable=True)
    edited_by = Column(String(255), nullable=True)
    source = Column(String(50), server_default=text("'GOOGLE_SHEETS'"))
    status = Column(String(50), nullable=False)  # SUCCESS, REJECTED
    created_at = Column(DateTime(timezone=True), server_default=text("CURRENT_TIMESTAMP"))

    report = relationship("Report", back_populates="change_logs")
