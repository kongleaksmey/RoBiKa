# Individual Role Specification: Oeng Naly
## Role: Database & Data Engineering Lead

### Core Responsibilities
1. **Database Schema Design (`rbk_DatabaseArchitecture.md`):**
   * Design relational tables (`companies`, `telegram_groups`, `employees`, `report_templates`, `template_fields`, `workbooks`, `reports`, `validation_errors`, `export_logs`).
   * Implement PostgreSQL `JSONB` columns for flexible report metric storage.
   * Establish unique constraints (e.g., `UNIQUE (employee_id, report_date)`) to prevent duplicate submissions.
2. **SQLAlchemy ORM Models (`src/models/`):**
   * Implement async SQLAlchemy 2.0 ORM models corresponding to the DDL schema.
   * Define relationships, foreign key cascades, and table attributes.
3. **Database Migrations (`alembic/`):**
   * Set up Alembic for version-controlled database migrations.
   * Write and test initial migration scripts (`alembic revision --autogenerate`).
4. **Indexing & Query Optimization:**
   * Create GIN indexes for JSONB columns (`data`).
   * Optimize foreign key lookups for Telegram chat IDs and user IDs.

### Key Deliverables
* `alembic.ini` & `alembic/` migration scripts
* `src/database.py` (Async engine & session maker)
* `src/models/*.py` (All ORM entity models)
