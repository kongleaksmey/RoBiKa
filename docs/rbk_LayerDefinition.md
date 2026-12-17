# RoBiKa — Layer Definition & Module Boundaries

RoBiKa enforces strict architectural separation of concerns across distinct layers to maintain high testability, scalability, and modularity.

---

## 1. Presentation & Ingestion Layer (`src/api/` & `src/bot/`)
* **Responsibility:** Handle incoming HTTP webhooks from Telegram and manage interactive conversational bot workflows.
* **Key Modules:**
  * `src/api/webhook.py`: Receives and authenticates Telegram webhooks.
  * `src/api/admin.py`: Serves Super Admin dashboard REST endpoints.
  * `src/bot/`: Manages Telegram commands (`/new`, `/today`, `/update`) and inline keyboards.

## 2. Validation & Business Logic Layer (`src/services/` & `src/schemas/`)
* **Responsibility:** Enforce business rules, data types, formatting, and validation tiers (`Pydantic`).
* **Key Modules:**
  * `src/schemas/`: Pydantic data transfer objects (DTOs) and payload validation models.
  * `src/services/validator.py`: Executes 4-tier validation (Format, Type, Business Rules, Group Config).
  * `src/services/ingestion.py`: Coordinates message parsing, error logging, and database commit.

## 3. Persistence & Data Layer (`src/models/` & `src/database.py`)
* **Responsibility:** Manage database connections, ORM models, and state persistence.
* **Key Modules:**
  * `src/database.py`: Async SQLAlchemy engine and session factory.
  * `src/models/`: Entity definitions (`companies`, `telegram_groups`, `employees`, `reports`, `validation_errors`, `export_logs`).

## 4. Integration & ETL Layer (`src/services/exporter.py` & `src/etl/`)
* **Responsibility:** Asynchronous synchronization with external systems (Google Sheets API) and scheduled batch reconciliation (Airflow).
* **Key Modules:**
  * `src/services/exporter.py`: Google Sheets API client (`gspread`) for idempotent row appending and retry queues.
  * `src/etl/midnight_reconciliation.py`: Nightly aggregation and missing report auditing.
