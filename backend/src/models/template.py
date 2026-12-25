import uuid

from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    UniqueConstraint,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import relationship
from src.database import Base


class ReportTemplate(Base):
    __tablename__ = "report_templates"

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
        UUID(as_uuid=True), ForeignKey("telegram_groups.id", ondelete="CASCADE"), nullable=True
    )
    name = Column(String(100), nullable=False)
    version = Column(Integer, server_default=text("1"))
    is_active = Column(Boolean, server_default=text("TRUE"))
    created_at = Column(DateTime(timezone=True), server_default=text("CURRENT_TIMESTAMP"))

    company = relationship("Company", back_populates="templates")
    group = relationship("TelegramGroup", back_populates="templates")
    fields = relationship("TemplateField", back_populates="template", cascade="all, delete-orphan")
    reports = relationship("Report", back_populates="template", cascade="all, delete-orphan")

    __table_args__ = (
        Index(
            "uq_active_template_per_group",
            "group_id",
            unique=True,
            postgresql_where=text("is_active = TRUE AND group_id IS NOT NULL"),
        ),
        Index(
            "uq_active_company_template",
            "company_id",
            unique=True,
            postgresql_where=text("is_active = TRUE AND group_id IS NULL"),
        ),
    )


class TemplateField(Base):
    __tablename__ = "template_fields"

    id = Column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        server_default=text("gen_random_uuid()"),
    )
    template_id = Column(
        UUID(as_uuid=True), ForeignKey("report_templates.id", ondelete="CASCADE"), nullable=False
    )
    field_key = Column(String(50), nullable=False)
    field_label = Column(String(100), nullable=False)
    data_type = Column(String(50), nullable=False)  # decimal, integer, date, text
    is_required = Column(Boolean, server_default=text("TRUE"))
    validation_rules = Column(JSONB, server_default=text("'{}'::jsonb"))

    __table_args__ = (UniqueConstraint("template_id", "field_key", name="uq_template_field_key"),)

    template = relationship("ReportTemplate", back_populates="fields")
