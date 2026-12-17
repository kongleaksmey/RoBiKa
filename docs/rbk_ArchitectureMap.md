# RoBiKa — System Architecture Map & Component Map

```
┌────────────────────────────────────────────────────────────────────────┐
│                              FRONTEND                                  │
│                   (Telegram Mini App / Admin Dashboard)                │
│             [React + Vite + Tailwind CSS UI for Super Admins]          │
└───────────────────────────────────┬────────────────────────────────    │
                                    │ REST API Calls (HTTP / JSON)
                                    ▼
┌────────────────────────────────────────────────────────────────────────┐
│                         BACKEND (FastAPI / Bot)                        │
│  [Admin API Router] ──► Manages Dynamic Templates & Spreadsheet Schema │
│  [Webhook Router]   ──► Receives Telegram Bot & Google Apps Script     │
│  [Bot Wizard Engine]──► Conversational State Machine                   │
│  [Validation Engine]──► Pydantic v2 (4-Tier Validation)                │
└───────────────────────────────────┬────────────────────────────────    │
                                    │ Async ORM (SQLAlchemy 2.0)         │
                                    ▼                                    │
┌────────────────────────────────────────────────────────────────────────┘
│                           POSTGRESQL DATABASE                          │
│  [companies] [telegram_groups] [employees] [report_templates]          │
│  [template_fields] [workbooks] [reports (JSONB)] [validation_errors]   │
│  [report_change_logs]                                                  │
└───────────────────────────────────┬────────────────────────────────    │
                                    │ Controlled Bidirectional Sync      │
                                    ▼                                    │
┌────────────────────────────────────────────────────────────────────────┘
│                        GOOGLE SHEETS / ETL                             │
│  [Google Sheets API / gspread] ──► Auto-Appends Columns & Rows         │
│  [Google Apps Script (onEdit)] ──► Sends Edits back to FastAPI Webhook │
│  [Apache Airflow]              ──► Midnight Reconciliation             │
└────────────────────────────────────────────────────────────────────────┘
```
