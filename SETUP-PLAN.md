# RoBiKa — Step-by-Step Implementation & Setup Plan

This comprehensive plan outlines the step-by-step roadmap to build, configure, test, and deploy **RoBiKa** utilizing **Python 3.12+**, **PostgreSQL 17**, a decoupled **Backend & Frontend**, and an isolated **`frontend/src/styles/`** directory, incorporating the employee report lifecycle and unidirectional admin sync protocols.

---

## Phase 1: Project Scaffolding & Monorepo Structure
*Goal: Initialize the decoupled folder structure for both backend and frontend.*

1. **Create Decoupled Structure:**
   * `backend/`: FastAPI application, Telegram bot, SQLAlchemy models, Pydantic schemas, validation engine, and export worker with dynamic header sync.
   * `frontend/`: React + Vite + Tailwind CSS Super Admin Dashboard & Mini App.
     * **`frontend/src/styles/`**: Dedicated styling directory containing `globals.css`, `tokens.css`, and `components.css`.
   * `docs/`: Project documentation (including `rbk_LifecycleAndAdminSync.md`).
2. **Configure Docker Compose:** Run PostgreSQL 17 container, FastAPI backend, and React frontend containers seamlessly together.

---

## Phase 2: Database Models & Alembic Migrations
*Goal: Implement relational ORM models supporting dynamic templates, template fields, and JSONB report storage in PostgreSQL 17.*

1. **Implement Database Core (`backend/src/database.py`):** Async SQLAlchemy session maker.
2. **Implement ORM Models (`backend/src/models/`):** Companies, Telegram Groups, Employees, Report Templates, Template Fields, Workbooks, Reports (`JSONB`), Validation Errors, and Export Logs.
3. **Run Alembic Migrations:** Generate and apply initial database migrations.

---

## Phase 3: Pydantic Validation & Dynamic Spreadsheet Exporter
*Goal: Build the 4-tier validation engine and dynamic Google Sheets header reconciliation service.*

1. **Implement Validation Engine (`backend/src/services/validator.py`):** Enforce format, type, business rules, and dynamic template rules.
2. **Implement Dynamic Exporter (`backend/src/services/exporter.py`):** Read existing Google Sheet Row 1 headers, compare against active `template_fields`, and automatically append new column headers if added by an admin. Enforce unidirectional sync rule (DB as source of truth).

---

## Phase 4: FastAPI Webhook & Telegram Bot State Machine
*Goal: Build the FastAPI webhook endpoint and interactive Telegram bot reporting wizard (`/new`, `/today`, `/update`).*

1. **Implement FastAPI Entrypoint (`backend/src/main.py`):** Register webhook and admin REST routers.
2. **Implement Telegram Bot Wizard & Lifecycle (`backend/src/bot/`):** 
   * Conversational state machine for `/new` wizard.
   * Status checking command (`/today`).
   * Pre-midnight report editing workflow (`/update`).

---

## Phase 5: Frontend Telegram Mini App & Super Admin Dashboard
*Goal: Build the React admin interface with centralized styling under `frontend/src/styles/`.*

1. **Setup React + Vite + Tailwind CSS (`frontend/`):**
2. **Implement Dashboard Views & Components:** Import shared tokens from `src/styles/` to maintain 100% design consistency.
   * KPI Summary Cards, Error Review Queue, and Dynamic Template Builder (for adding columns safely).

---

## Phase 6: Testing, CI/CD, & Deployment
*Goal: Execute Pytest test suites and deploy.*
