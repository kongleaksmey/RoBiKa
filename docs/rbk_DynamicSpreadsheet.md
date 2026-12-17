# RoBiKa — Dynamic Google Sheets Schema Evolution & Column Addition

## 1. The Challenge: Spreadsheet Schema Drift
In real-world business operations, Super Admins frequently need to modify their reporting structure. For example, a company might suddenly decide they want to track two new metrics: `Inventory Count` and `Customer Satisfaction Rating`. 

If a Google Sheet workbook has new columns added (or existing columns reordered/renamed), a naive integration script would break or write data into the wrong columns. RoBiKa handles this dynamically through **Template Versioning**, **Dynamic Column Mapping**, and **Header Synchronization**.

---

## 2. How RoBiKa Handles Dynamic Spreadsheet Columns

### A. Dynamic Template Configuration (`report_templates` & `template_fields`)
As defined in RoBiKa's database architecture, report fields are not hardcoded into SQL tables or export scripts. They are managed dynamically:
* `report_templates`: Stores active template versions per company.
* `template_fields`: Stores individual field definitions (`field_key`, `field_label`, `data_type`, `is_required`).
* When a Super Admin adds a new field via the Admin Dashboard or Mini App, a new `template_field` record is created, and the template version increments (e.g., from `v1` to `v2`).

### B. Google Sheets Header Synchronization & Auto-Healing
When RoBiKa initializes or when an admin updates a template, the export worker executes a **Header Reconciliation Protocol** before appending any rows:

1. **Read Existing Headers:** RoBiKa reads Row 1 of the target Google Sheet worksheet (`worksheet.row_values(1)`).
2. **Compare with Template Definition:** It compares the current sheet headers against the active `template_fields` configuration in PostgreSQL.
3. **Auto-Addition / Migration:** 
   * If a new field (e.g., `inventory_count`) exists in the template but is missing from the Google Sheet header row, RoBiKa **automatically appends the new column header** to the next available column in Row 1.
   * Existing columns are mapped dynamically by their `field_key` rather than hardcoded column indices (e.g., column `C` vs column `E`).
4. **Order Mapping:** When appending a new daily report row, RoBiKa constructs the row array dynamically based on the current sheet header order, ensuring data always lands in the correct column even if columns were added or rearranged.

---

## 3. Updated Project Architecture: Frontend (Mini App) & Backend Separation

To support a clean, modern architecture, RoBiKa's codebase separates the **Frontend (Telegram Mini App / Admin Dashboard)** from the **Backend (FastAPI Core & Telegram Bot Service)**.

### Updated Directory Structure
```text
robika/
├── backend/                   # FastAPI Backend & Bot Service
│   ├── src/
│   │   ├── api/               # FastAPI routers (webhook, admin, dynamic templates)
│   │   ├── bot/               # Telegram bot handlers & conversational wizards
│   │   ├── models/            # SQLAlchemy ORM models
│   │   ├── schemas/           # Pydantic validation schemas
│   │   ├── services/          # Validator, Exporter (with dynamic header sync), Ingestion
│   │   ├── etl/               # Midnight reconciliation scripts
│   │   ├── config.py
│   │   ├── database.py
│   │   └── main.py
│   ├── alembic/               # Database migrations
│   ├── tests/                 # Pytest test suite
│   ├── Dockerfile
│   └── pyproject.toml
│
├── frontend/                  # Telegram Mini App / Super Admin Dashboard
│   ├── src/
│   │   ├── components/        # UI components (KPI cards, Report Tables, Template Builder)
│   │   ├── pages/             # Dashboard, Group Config, Error Review
│   │   ├── services/          # API client for backend communication
│   │   ├── App.jsx            # Main application component
│   │   └── main.jsx           # React entrypoint
│   ├── package.json           # Node.js dependencies (React, Vite, Tailwind CSS)
│   └── Dockerfile
│
├── docs/                      # Project documentation & specs
├── docker-compose.yml         # Container orchestration for postgres, backend, frontend
└── .env
```
