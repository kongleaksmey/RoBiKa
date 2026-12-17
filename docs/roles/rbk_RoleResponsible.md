# RoBiKa — Team Role Responsibilities & Briefing

## Team Overview (6 Members)
RoBiKa is built by a dedicated team of 6 engineering students. To ensure clean separation of concerns, high parallel efficiency, and clear accountability, the project responsibilities are divided across six specialized technical domains:

1. **Kong Leak Smey** — Lead Architect & Backend Lead
2. **Oeng Naly** — Database & Data Engineering Lead
3. **Mong Gekleang** — Telegram Bot & State Machine Developer
4. **Sao Sochealika** — Validation Engine & Business Logic Specialist
5. **Bet Sreypich** — Google Sheets Integration & ETL Specialist
6. **Sitha Viyalin** — QA, Testing & Admin Dashboard Lead

---

## High-Level Responsibility Matrix

| Member | Primary Domain | Core Deliverables & Responsibilities | Individual Spec File |
| :--- | :--- | :--- | :--- |
| **Kong Leak Smey** | Architecture & FastAPI | System architecture, FastAPI application setup, webhook routing, middleware, and project orchestration. | `rbk_Kong_Leak_Smey.md` |
| **Oeng Naly** | PostgreSQL & ORM | Database design, SQLAlchemy ORM models, Alembic migrations, JSONB schema handling, and indexing. | `rbk_Oeng_Naly.md` |
| **Mong Gekleang** | Telegram Bot & UI | Telegram bot configuration, command router (`/new`, `/today`, `/update`), conversation handlers, and inline keyboards. | `rbk_Mong_Gekleang.md` |
| **Sao Sochealika** | Validation & Business Logic | Pydantic v2 schemas, 4-tier validation engine, error code handling (`E001`-`E009`), and correction prompt generation. | `rbk_Sao_Sochealika.md` |
| **Bet Sreypich** | Google Sheets & ETL | Google Sheets API (`gspread`) integration, asynchronous export queue, idempotent row appending, and retry logic. | `rbk_Bet_Sreypich.md` |
| **Sitha Viyalin** | QA, Testing & Admin API | Pytest unit/integration test suites, CI/CD pipeline configuration, and Super Admin reporting endpoints. | `rbk_Sitha_Viyalin.md` |

---

## Collaboration & Git Workflow
* **Branching Strategy:** Main branch (`main`), integration branch (`dev`), and feature branches per member (`feature/bot-wizard`, `feature/db-models`, etc.).
* **Code Reviews:** Every pull request into `dev` requires at least one peer review from another team member.
* **Daily Standup:** Synchronize blockers, API contracts between FastAPI and Telegram bot, and database schema updates.
