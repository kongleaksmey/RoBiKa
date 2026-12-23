import uuid
from sqlalchemy import Column, String, Integer, Boolean, DateTime, ForeignKey, text
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import relationship
from src.database import Base

class ReportTemplate(Base):
    __tablename__ = "report_templates"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, server_default=text("gen_random_uuid()"))
    company_id = Column(UUID(as_uuid=True), ForeignKey("companies.id", ondelete="CASCADE"), nullable=False)
    group_id = Column(UUID(as_uuid=True), ForeignKey("telegram_groups.id", ondelete="CASCADE"), nullable=True)
    name = Column(String(100), nullable=False)
    version = Column(Integer, server_default=text("1"))
    is_active = Column(Boolean, server_default=text("TRUE"))
    created_at = Column(DateTime(timezone=True), server_default=text("CURRENT_TIMESTAMP"))

    company = relationship("Company", back_populates="templates")
    group = relationship("TelegramGroup", back_populates="templates")
    fields = relationship("TemplateField", back_populates="template", cascade="all, delete-orphan")
    reports = relationship("Report", back_populates="template", cascade="all, delete-orphan")

class TemplateField(Base):
    __tablename__ = "template_fields"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, server_default=text("gen_random_uuid()"))
    template_id = Column(UUID(as_uuid=True), ForeignKey("report_templates.id", ondelete="CASCADE"), nullable=False)
    field_key = Column(String(50), nullable=False)
    field_label = Column(String(100), nullable=False)
    data_type = Column(String(50), nullable=False) # decimal, integer, date, text
    is_required = Column(Boolean, server_default=text("TRUE"))
    validation_rules = Column(JSONB, server_default=text("'{}'::jsonb"))

    template = relationship("ReportTemplate", back_populates="fields")
