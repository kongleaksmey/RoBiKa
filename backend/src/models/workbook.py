import uuid

from sqlalchemy import Column, DateTime, ForeignKey, String, UniqueConstraint, text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from src.database import Base


class Workbook(Base):
    __tablename__ = "workbooks"

    id = Column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        server_default=text("gen_random_uuid()"),
    )
    group_id = Column(
        UUID(as_uuid=True), ForeignKey("telegram_groups.id", ondelete="CASCADE"), nullable=True
    )
    company_id = Column(
        UUID(as_uuid=True), ForeignKey("companies.id", ondelete="CASCADE"), nullable=True
    )
    spreadsheet_id = Column(String(255), nullable=False)
    spreadsheet_url = Column(String(500), nullable=True)
    admin_email = Column(String(255), nullable=True)
    sheet_name = Column(String(100), server_default=text("'Sheet1'"))
    last_synced_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=text("CURRENT_TIMESTAMP"))

    __table_args__ = (UniqueConstraint("company_id", name="unique_company_workbook"),)

    group = relationship("TelegramGroup", back_populates="workbook")
    company = relationship("Company", back_populates="workbooks")
