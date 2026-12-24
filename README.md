# RoBiKa — Automated Telegram-Based Employee Daily Reporting & Data Pipeline System

## Repository standard

RoBiKa follows a component-oriented repository layout:

```text
.
├── backend/          FastAPI, Telegram bot, SQLAlchemy, Alembic
├── frontend/         React/Vite Mini App
├── docs/             Architecture and operations documentation
├── .github/workflows CI checks
├── docker-compose.yml
├── .env.example
├── VERSION
└── pyproject.toml
```

Runtime secrets must be provided through environment variables or a secrets manager, not committed
to Git. Copy `.env.example` when running the local Compose stack:

```powershell
Copy-Item .env.example .env
docker compose up --build
```

Local services:

| Service | Address |
|---|---|
| Frontend | http://localhost:3000 |
| Backend/API docs | http://localhost:8000/docs |
| PostgreSQL | localhost:5435 |

**RoBiKa** is a production-grade Data Engineering project designed for Small and Medium Enterprises (SMEs). It bridges the gap between informal Telegram group chat updates and structured, reliable analytical storage in PostgreSQL 17, coupled with real-time cloud synchronization to Google Sheets, controlled bidirectional spreadsheet editing, and automated midnight ETL batch reconciliation.

---

## 🏗️ Project Architecture & Tech Stack

```
[ Telegram Group ] 
       │ (Employees interact with bot wizards / Mini App)
       ▼
[ FastAPI Backend & Telegram Bot (Python 3.12+ / uv) ]
       │
       ▼
[ 4-Tier Pydantic v2 Validation Engine ]
       │
       ▼
[ PostgreSQL 17 Single Source of Truth (JSONB flexibility) ]
       ├──► [ Google Sheets API / gspread ] (Dynamic Header Sync & Idempotent Upsert)
       ├──► [ Google Apps Script webhook ] (Controlled Bidirectional Sheet Edits ⇄ PostgreSQL)
       └──► [ Apache Airflow / APScheduler ] (Midnight ETL Reconciliation & Compliance Audit)
```

### Core Technologies
* **Backend:** Python 3.12+, **`uv`** package manager, FastAPI, Uvicorn, SQLAlchemy 2.0 (AsyncIO), Alembic, Pydantic v2.
* **Database:** PostgreSQL 17 (Relational core + Hybrid JSONB dynamic report payload storage).
* **Messaging & Interface:** Telegram Bot API (`python-telegram-bot` v21+), Telegram Mini App.
* **Frontend:** React 18+, Vite, Tailwind CSS (with centralized styling under `frontend/src/styles/`).
* **Cloud Delivery & ETL:** Google Sheets API (`gspread`), Google Apps Script, Apache Airflow / APScheduler.
* **Infrastructure & Testing:** Docker & Docker Compose, Pytest & HTTPX.

---

## 📁 Repository Structure

```text
robika/
├── backend/                   # FastAPI Backend & Telegram Bot Service
│   ├── src/
│   │   ├── api/               # FastAPI routers (webhooks, sheets changes)
│   │   ├── bot/               # Telegram bot wizards & Google Apps Script template
│   │   ├── models/            # SQLAlchemy 2.0 ORM models (reports, audit logs, JSONB)
│   │   ├── schemas/           # Pydantic v2 validation DTOs
│   │   ├── services/          # 4-tier validator & dynamic Google Sheets exporter
│   │   ├── etl/               # Midnight reconciliation scripts
│   │   ├── database.py        # Async database session factory
│   │   └── main.py            # FastAPI application entrypoint
│   ├── alembic/               # Database version-controlled migrations
│   ├── tests/                 # Pytest test suites
│   ├── uv.lock                # uv lock file for reproducible builds
│   └── pyproject.toml         # Python project configuration
│
├── frontend/                  # Telegram Mini App & Super Admin Dashboard
│   ├── src/
│   │   ├── styles/            # Centralized design tokens (globals.css, tokens.css, components.css)
│   │   ├── components/        # Dashboard KPIs, Template Manager, Audit Log Viewer
│   │   ├── App.jsx            # Main React application
│   │   └── main.jsx           # React entrypoint
│   ├── package.json           # Node.js dependencies
│   └── vite.config.js         # Vite configuration
│
├── docs/                      # Comprehensive technical documentation & specifications
│   ├── rbk_Description.md
│   ├── rbk_DatabaseArchitecture.md
│   ├── rbk_DynamicSpreadsheet.md
│   ├── rbk_LifecycleAndAdminSync.md
│   ├── rbk_MiniAppDefinition.md
│   ├── rbk_Styling.md
│   ├── rbk_ArchitectureMap.md
│   ├── rbk_SetupGuide.md
│   ├── rbk_Migration.md
│   └── rbk_ReadingGuide.md
│
├── docker-compose.yml         # PostgreSQL 17 container orchestration
├── SETUP-PLAN.md              # Master implementation roadmap
├── proposal.docx              # Complete formal project proposal
└── README.md                  # Project overview
```

---

## 🚀 Quick Start Guide (using `uv`)

1. **Start PostgreSQL Database:**
   ```bash
   docker-compose up -d
   ```
2. **Start Backend (FastAPI with `uv`):**
   ```bash
   cd backend
   uv venv
   .\.venv\Scripts\Activate.ps1
   uv pip install -e .
   uv run alembic upgrade head
   uv run uvicorn src.main:app --reload --port 8000
   ```
3. **Start Frontend (React Admin Dashboard & Mini App):**
   ```bash
   cd frontend
   npm install
   npm run dev
   ```

---

## 📚 Documentation & Proposal
* Comprehensive reading guide: `docs/rbk_ReadingGuide.md`
* Formal proposal document: `proposal.docx` (in root directory)
* Setup guide: `docs/rbk_SetupGuide.md`
