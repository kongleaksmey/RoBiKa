import uuid

from sqlalchemy import BigInteger, Boolean, Column, DateTime, ForeignKey, String, text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from src.database import Base


class Employee(Base):
    __tablename__ = "employees"

    id = Column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        server_default=text("gen_random_uuid()"),
    )
    company_id = Column(
        UUID(as_uuid=True), ForeignKey("companies.id", ondelete="CASCADE"), nullable=False
    )
    group_id = Column(
        UUID(as_uuid=True), ForeignKey("telegram_groups.id", ondelete="SET NULL"), nullable=True
    )
    telegram_user_id = Column(BigInteger, unique=True, nullable=False)
    username = Column(String(100), nullable=True)
    full_name = Column(String(255), nullable=False)
    is_active = Column(Boolean, server_default=text("TRUE"))
    created_at = Column(DateTime(timezone=True), server_default=text("CURRENT_TIMESTAMP"))

    company = relationship("Company", back_populates="employees")
    group = relationship("TelegramGroup", back_populates="employees")
    reports = relationship("Report", back_populates="employee", cascade="all, delete-orphan")
