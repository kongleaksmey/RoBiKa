# RoBiKa — Team Reading Guide & Document Walkthrough

Welcome to the RoBiKa project documentation! Because our team consists of 6 members working across different specialized domains, this reading guide will help you navigate our documentation **step-by-step in the correct chronological order**.

Before you start writing code or implementing your specific module, please read through the documents in the order listed below.

---

## 🗺️ Recommended Reading Order

### Step 1: Understand the Big Picture (Must read for everyone)
* 📄 **`docs/rbk_Description.md`**
  * **What it covers:** The core problem statement, system objectives, end-to-end data flow, the complete tech stack (Python 3.12+, PostgreSQL 17, FastAPI, React, Telegram Bot API, Google Sheets API), and error-handling protocols.
  * **Why read it first:** Gives everyone a shared understanding of what RoBiKa is and how all pieces connect.

### Step 2: Understand Team Roles & Individual Responsibilities
* 📄 **`docs/rbk_RoleResponsible.md`**
  * **What it covers:** The team roster (6 members) and high-level responsibilities.
* 📄 **Your Individual Role File (`docs/rbk_[Your_Name].md` or `docs/roles/`)**
  * **What it covers:** Your specific deliverables, code files you own, and milestones. Find your name below:
    * Kong Leak Smey ➔ `docs/rbk_Kong_Leak_Smey.md`
    * Oeng Naly ➔ `docs/rbk_Oeng_Naly.md`
    * Mong Gekleang ➔ `docs/rbk_Mong_Gekleang.md`
    * Sao Sochealika ➔ `docs/rbk_Sao_Sochealika.md`
    * Bet Sreypich ➔ `docs/rbk_Bet_Sreypich.md`
    * Sitha Viyalin ➔ `docs/rbk_Sitha_Viyalin.md`

### Step 3: Understand the Architecture, Database, & Dynamic Features
* 📄 **`docs/rbk_ArchitectureMap.md`**
  * **What it covers:** Visual diagram of the decoupled Frontend, Backend, PostgreSQL 17 database, and Google Sheets synchronization.
* 📄 **`docs/rbk_DatabaseArchitecture.md`**
  * **What it covers:** Relational schema design, PostgreSQL `JSONB` flexibility, indexes, and full DDL script. *(Especially crucial for database and backend developers).*
* 📄 **`docs/rbk_DynamicSpreadsheet.md`**
  * **What it covers:** How RoBiKa handles dynamic spreadsheet column additions and header auto-healing.
* 📄 **`docs/rbk_LifecycleAndAdminSync.md`**
  * **What it covers:** Employee report lifecycle (`/today`, `/update`) and the unidirectional admin sync protocol (PostgreSQL as single source of truth).

### Step 4: Understand UI/UX Standards, Layer Boundaries, & Mini App
* 📄 **`docs/rbk_LayerDefinition.md`**
  * **What it covers:** Module boundaries separating Presentation, Validation, Persistence, and ETL layers.
* 📄 **`docs/rbk_Styling.md`**
  * **What it covers:** Telegram bot tone/formatting guidelines and the centralized `frontend/src/styles/` architecture (tokens, global CSS) for the React frontend.
* 📄 **`docs/rbk_MiniAppDefinition.md`**
  * **What it covers:** Functional specifications for the Telegram Mini App / Super Admin Dashboard (KPI monitor, template builder, error queues).

### Step 5: Get Your Environment Ready & Follow the Master Plan
* 📄 **`docs/rbk_SetupGuide.md`**
  * **What it covers:** Step-by-step instructions to set up Python 3.12+, Node.js, Docker Compose, PostgreSQL 17, and environment variables (`.env`).
* 📄 **`docs/rbk_Migration.md`**
  * **What it covers:** How to use Alembic for database migrations and best practices for PostgreSQL `JSONB`.
* 📄 **`SETUP-PLAN.md`**
  * **What it covers:** The 6-phase master implementation roadmap from scaffolding to deployment.

---

### Summary Checklist for New Team Members
1. [ ] Read `docs/rbk_Description.md`
2. [ ] Read `docs/rbk_RoleResponsible.md` and your specific `docs/rbk_[Name].md` file
3. [ ] Read Architecture & Data docs (`rbk_ArchitectureMap.md`, `rbk_DatabaseArchitecture.md`, `rbk_DynamicSpreadsheet.md`, `rbk_LifecycleAndAdminSync.md`)
4. [ ] Read UI/UX & Mini App docs (`rbk_LayerDefinition.md`, `rbk_Styling.md`, `rbk_MiniAppDefinition.md`)
5. [ ] Read `docs/rbk_SetupGuide.md` and set up your local development environment
6. [ ] Review `SETUP-PLAN.md` to track current sprint milestones
