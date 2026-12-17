# RoBiKa — Comprehensive System Specification & Development Guide

## 1. Executive Summary & Problem Statement
Small and Medium Enterprises (SMEs) often rely on Telegram groups for daily employee reporting (sales, customer counts, expenses, and operational issues). Traditionally, these reports are submitted as free-form text messages. This leads to severe data quality issues: typos, missing fields, inconsistent formatting, lost reports in chat history, and tedious manual data entry into spreadsheets by managers.

**RoBiKa** solves this by introducing a structured, automated, and interactive reporting pipeline. Employees submit reports directly within Telegram using guided interactive commands and wizard flows. RoBiKa validates the input instantly, stores the structured data durably in a **PostgreSQL** database, and asynchronously syncs verified records into company-specific **Google Sheets** while powering robust error handling, dynamic schema evolution, and midnight ETL reconciliation.

---

## 2. System Objectives & Key Features
* **Zero-Friction Employee UX:** Employees interact entirely within Telegram without needing external apps or memorizing rigid text templates.
* **Interactive State Machine:** Guided multi-step wizards (`/new`) with inline keyboards (`[🟢 No Issues]`, `[📅 Today]`) ensure 100% data compliance at the point of entry.
* **Immediate Validation:** Data types, decimals, dates, and business rules are validated instantly before database commit.
* **Robust Error Handling:** Invalid inputs do not get discarded; they are recorded with standardized error codes (`E001`-`E009`) and accompanied by actionable correction feedback.
* **Single Source of Truth:** PostgreSQL stores raw metadata, structured submissions, audit logs, and processing states.
* **Dynamic Spreadsheet Schema Evolution:** Automatically syncs new report columns added by Super Admins directly into Google Sheet headers without breaking exports.
* **Cloud Spreadsheet Delivery:** Google Sheets serves as the real-time reporting dashboard for managers, updated asynchronously via API with strict idempotency.
* **Midnight ETL & Reconciliation:** Automated batch processing reconciles missing reports, computes daily/weekly aggregates, and retries failed exports.

---

## 3. Detailed End-to-End Architecture & Data Flow

```
[ Telegram Group ] 
       │ (Employee triggers /new)
       ▼
[ Telegram Bot API / Webhook (FastAPI) ]
       │
       ▼
[ Conversation State Machine ] ──► Manages multi-step user input session
       │
       ▼
[ Pydantic Validation Engine ] ──► Checks data types, bounds, and business rules
       ├── [ Invalid ] ──────────► Records in `validation_errors` + sends correction prompt
       └── [ Validated ] ────────► Commits structured report to PostgreSQL (`reports`)
                                          │
                                          ├──► [ Asynchronous Queue Worker ] ──► Writes to Google Sheets API (`gspread`) with Dynamic Header Sync
                                          └──► [ Apache Airflow / APScheduler ] ─► Midnight ETL Reconciliation & Aggregation
```

---

## 4. Comprehensive Technology Stack (Latest Stable Versions)

### A. Core Backend & API Layer
* **Python 3.12+ / 3.13**: Utilizing the latest stable Python release for maximum performance, typing enhancements, and speed improvements.
* **FastAPI**: High-performance async web framework for receiving Telegram webhooks and serving Admin REST APIs.
* **Uvicorn**: ASGI server implementation for FastAPI.

### B. Messaging & Bot Interface
* **Telegram Bot API**: Webhook-based event ingestion.
* **`python-telegram-bot` (v21+)**: Asynchronous Telegram bot framework supporting Application, Handlers, ConversationHandlers, and Inline Keyboards.

### C. Data Validation & Processing
* **Pydantic v2**: Strict runtime data parsing, type coercion, and validation models.
* **Decimal & Date Libraries**: Native Python `decimal` (preventing floating-point errors in financial calculations) and `datetime`.

### D. Database & Persistence Layer
* **PostgreSQL 16+ / 17**: Relational database serving as the core source of truth, featuring advanced JSONB query performance.
* **SQLAlchemy 2.0 (AsyncIO)**: Modern Python ORM for database interactions.
* **Alembic**: Database migration version control.
* **PostgreSQL JSONB**: Hybrid NoSQL storage for flexible, dynamic report fields without schema alterations.

### E. Spreadsheet Delivery Layer
* **Google Sheets API / `gspread`**: Python library for programmatic interaction with Google Sheets, supporting row appending, cell formatting, and dynamic header reconciliation.

### F. ETL & Orchestration
* **Apache Airflow** (or lightweight **APScheduler** for local development): Orchestrates midnight reconciliation, missing report checks, and export queue retries.

### G. Frontend (Telegram Mini App / Admin Dashboard)
* **React 18+ / Vite**: Fast, modern frontend framework for the Super Admin dashboard and Mini App.
* **Tailwind CSS**: Utility-first CSS framework configured via a centralized `styles/` directory to guarantee absolute design consistency.

### H. DevOps & Infrastructure
* **Docker & Docker Compose**: Containerizes PostgreSQL, FastAPI backend, and React frontend services.
* **Pytest & HTTPX**: Comprehensive unit and integration testing suite.

---

## 5. Frontend Styling Architecture (`frontend/src/styles/`)
To maintain strict design consistency across all pages and prevent inline style drift, all styling rules, tokens, and design variables are isolated in a dedicated `frontend/src/styles/` directory:
```text
frontend/src/
├── styles/
│   ├── globals.css         # Global CSS resets, root variables, Tailwind imports
│   ├── tokens.css          # Design system color tokens, typography scales, spacing
│   └── components.css      # Shared reusable component utility classes
├── components/             # Reusable UI components (pure markup/logic, importing from styles)
├── pages/                  # Dashboard pages
└── App.jsx
```

---

## 6. Detailed Telegram Workflow Specification

### The `/new` Wizard State Machine
1. **Trigger:** Employee types `/new`.
2. **State 1 (Date):** Bot presents an inline button `[📅 Today: YYYY-MM-DD]` or allows custom date entry.
3. **State 2 (Sales):** Bot prompts for sales amount. Validates that input is numeric and $\ge 0$.
4. **State 3 (Customers):** Bot prompts for customer count. Validates integer $\ge 0$.
5. **State 4 (Expenses):** Bot prompts for expenses. Validates numeric $\ge 0$.
6. **State 5 (Problems):** Bot prompts for issues with an inline button `[🟢 No Issues]`.
7. **Confirmation & Commit:** Bot displays a summary card. User clicks `[✅ Confirm Submission]`. Record is saved to PostgreSQL and queued for Google Sheets.

---

## 7. Error Handling Architecture & Error Codes

| Error Code | Description | Example Scenario | System Response & Action |
| :--- | :--- | :--- | :--- |
| **E001** | Invalid Command Format | Malformed command syntax | Bot replies with usage guide |
| **E002** | Missing Required Field | Skipping sales or customer count | Wizard prompts user to re-enter field |
| **E003** | Invalid Data Type | Entering `"abc"` for sales | Bot rejects input, requests valid number |
| **E004** | Invalid Value Range | Negative customer count (`-5`) | Bot rejects input, requests positive integer |
| **E005** | Unknown Employee | Unregistered Telegram user ID | Bot instructs user to contact Super Admin |
| **E006** | Duplicate Submission | Submitting twice on same date | Bot warns of duplicate and asks if they want to `/update` |
| **E007** | Unknown Group | Bot added to unregistered chat ID | Bot alerts administrator |
| **E008** | Google Sheets API Failure | Spreadsheet temporarily unavailable | PostgreSQL retains record, export worker retries with exponential backoff |
| **E009** | Database Failure | Connection timeout | Safe ingestion retry mechanism |

---

## 8. Security, Environment, & Configuration
* **Environment Variables (`.env`):** Store sensitive secrets (Telegram Bot Token, PostgreSQL connection string, Google Service Account JSON path, Webhook secret hash).
* **Webhook Security:** Verify Telegram's `X-Telegram-Bot-Api-Secret-Token` header on incoming webhooks to prevent unauthorized requests.
* **Role-Based Access Control (RBAC):** Restrict admin endpoints and spreadsheet reconfiguration commands strictly to registered Super Admin Telegram user IDs.
