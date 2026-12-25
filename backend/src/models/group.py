import uuid

from sqlalchemy import BigInteger, Boolean, Column, DateTime, ForeignKey, String, text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from src.database import Base


class TelegramGroup(Base):
    __tablename__ = "telegram_groups"

    id = Column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        server_default=text("gen_random_uuid()"),
    )
    company_id = Column(
        UUID(as_uuid=True), ForeignKey("companies.id", ondelete="CASCADE"), nullable=False
    )
    chat_id = Column(BigInteger, unique=True, nullable=False)
    group_name = Column(String(255), nullable=False)
    is_active = Column(Boolean, server_default=text("TRUE"))
    created_at = Column(DateTime(timezone=True), server_default=text("CURRENT_TIMESTAMP"))

    company = relationship("Company", back_populates="groups")
    templates = relationship("ReportTemplate", back_populates="group")
    employees = relationship("Employee", back_populates="group", cascade="all, delete-orphan")
    workbook = relationship(
        "Workbook", back_populates="group", uselist=False, cascade="all, delete-orphan"
    )
    reports = relationship("Report", back_populates="group", cascade="all, delete-orphan")
