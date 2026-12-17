# RoBiKa — Database Architecture Specification

## 1. Database Design Philosophy
RoBiKa’s database architecture is built on three core pillars:
1. **Relational Integrity:** Ensures strict mapping between Companies, Telegram Groups, Employees, and Google Sheet Workbooks using foreign keys and cascading rules.
2. **Dynamic Flexibility (JSONB):** Report metrics are stored in a PostgreSQL `JSONB` column. This allows Super Admins to configure new reporting fields (e.g., adding `inventory_count` or `satisfaction_score`) without requiring database schema migrations (`ALTER TABLE`).
3. **Auditability & Fault Tolerance:** Complete tracking of raw inputs, validation failures (`validation_errors`), export synchronization attempts (`export_logs`), and direct spreadsheet modifications (`report_change_logs`).

---

## 2. Entity-Relationship Summary

* **`companies`** ──(1:N)──> **`telegram_groups`**
* **`companies`** ──(1:N)──> **`employees`**
* **`companies`** ──(1:N)──> **`report_templates`**
* **`telegram_groups`** ──(1:1)──> **`workbooks`**
* **`telegram_groups`** ──(1:N)──> **`employees`**
* **`report_templates`** ──(1:N)──> **`template_fields`**
* **`employees`** ──(1:N)──> **`reports`**
* **`reports`** ──(1:N)──> **`validation_errors`**
* **`reports`** ──(1:N)──> **`export_logs`**
* **`reports`** ──(1:N)──> **`report_change_logs`**

---

## 3. Complete PostgreSQL DDL Schema

```sql
-- Enable UUID extension
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

--------------------------------------------------------------------------------
-- 1. TENANT & ORGANIZATION TABLES
--------------------------------------------------------------------------------

CREATE TABLE companies (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name VARCHAR(255) NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE telegram_groups (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    company_id UUID REFERENCES companies(id) ON DELETE CASCADE,
    chat_id BIGINT UNIQUE NOT NULL, -- Telegram group chat ID
    group_name VARCHAR(255) NOT NULL,
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE employees (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    company_id UUID REFERENCES companies(id) ON DELETE CASCADE,
    group_id UUID REFERENCES telegram_groups(id) ON DELETE SET NULL,
    telegram_user_id BIGINT UNIQUE NOT NULL, -- Telegram user ID
    username VARCHAR(100),
    full_name VARCHAR(255) NOT NULL,
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

--------------------------------------------------------------------------------
-- 2. DYNAMIC TEMPLATE CONFIGURATION TABLES
--------------------------------------------------------------------------------

CREATE TABLE report_templates (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    company_id UUID REFERENCES companies(id) ON DELETE CASCADE,
    name VARCHAR(100) NOT NULL, -- e.g., "Standard Daily Sales Report"
    version INT DEFAULT 1,
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE template_fields (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    template_id UUID REFERENCES report_templates(id) ON DELETE CASCADE,
    field_key VARCHAR(50) NOT NULL,    -- e.g., "sales", "customers"
    field_label VARCHAR(100) NOT NULL,  -- e.g., "Sales Amount ($)"
    data_type VARCHAR(50) NOT NULL,     -- 'decimal', 'integer', 'date', 'text'
    is_required BOOLEAN DEFAULT TRUE,
    validation_rules JSONB DEFAULT '{}' -- e.g., {"min": 0, "max": 1000000}
);

--------------------------------------------------------------------------------
-- 3. INTEGRATION & TRANSACTIONAL TABLES
--------------------------------------------------------------------------------

CREATE TABLE workbooks (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    group_id UUID REFERENCES telegram_groups(id) ON DELETE CASCADE,
    spreadsheet_id VARCHAR(255) NOT NULL, -- Google Sheets Spreadsheet ID from URL
    sheet_name VARCHAR(100) DEFAULT 'Sheet1',
    last_synced_at TIMESTAMP WITH TIME ZONE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE reports (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    group_id UUID REFERENCES telegram_groups(id) ON DELETE CASCADE,
    employee_id UUID REFERENCES employees(id) ON DELETE CASCADE,
    template_id UUID REFERENCES report_templates(id) ON DELETE CASCADE,
    report_date DATE NOT NULL,
    
    -- Hybrid JSONB storage for dynamic form fields
    -- Example: {"sales": 250.00, "customers": 15, "expenses": 40.00, "problems": "No issues"}
    data JSONB NOT NULL,
    
    status VARCHAR(50) NOT NULL DEFAULT 'PENDING', -- PENDING, VALIDATED, EXPORTED, REJECTED
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    
    -- Prevent duplicate daily reports per employee (configurable policy)
    CONSTRAINT unique_employee_daily_report UNIQUE (employee_id, report_date)
);

CREATE TABLE validation_errors (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    report_id UUID REFERENCES reports(id) ON DELETE CASCADE,
    error_code VARCHAR(10) NOT NULL, -- e.g., 'E001', 'E003'
    field_name VARCHAR(50),
    error_message TEXT NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE export_logs (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    report_id UUID REFERENCES reports(id) ON DELETE CASCADE,
    spreadsheet_id VARCHAR(255) NOT NULL,
    status VARCHAR(50) NOT NULL, -- 'SUCCESS', 'FAILED', 'PENDING_RETRY'
    retry_count INT DEFAULT 0,
    error_details TEXT,
    exported_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE report_change_logs (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    report_uuid UUID REFERENCES reports(id) ON DELETE CASCADE,
    field_name VARCHAR(50) NOT NULL,
    old_value TEXT,
    new_value TEXT,
    edited_by VARCHAR(255),
    source VARCHAR(50) DEFAULT 'GOOGLE_SHEETS',
    status VARCHAR(50) NOT NULL, -- 'SUCCESS', 'REJECTED'
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

--------------------------------------------------------------------------------
-- 4. INDEXES FOR PERFORMANCE OPTIMIZATION
--------------------------------------------------------------------------------

CREATE INDEX idx_reports_date ON reports(report_date);
CREATE INDEX idx_reports_status ON reports(status);
CREATE INDEX idx_reports_data_gin ON reports USING GIN (data); -- Fast JSONB querying
CREATE INDEX idx_export_logs_status ON export_logs(status);
CREATE INDEX idx_report_change_logs_uuid ON report_change_logs(report_uuid);
CREATE INDEX idx_employees_telegram_user ON employees(telegram_user_id);
CREATE INDEX idx_telegram_groups_chat ON telegram_groups(chat_id);
