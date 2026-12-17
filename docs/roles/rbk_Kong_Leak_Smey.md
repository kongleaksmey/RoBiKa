# Individual Role Specification: Kong Leak Smey
## Role: Lead Architect & Backend Lead

### Core Responsibilities
1. **System Architecture & Design:** Oversee the overall architecture of RoBiKa, ensuring clean separation between the Telegram interface, FastAPI backend, PostgreSQL database, and Google Sheets export layer.
2. **FastAPI Application Core (`src/main.py`):**
   * Initialize the FastAPI application instance.
   * Configure CORS middleware, error handlers, and application logging.
   * Register API routers for Telegram webhooks and Super Admin dashboards.
3. **Webhook Security & Routing (`src/api/webhook.py`):**
   * Implement secure Telegram webhook ingestion endpoints.
   * Validate Telegram secret tokens (`X-Telegram-Bot-Api-Secret-Token`) to prevent spoofing.
   * Coordinate incoming updates with the bot state machine and ingestion pipeline.
4. **Environment & Configuration Management (`src/config.py`):**
   * Set up Pydantic `BaseSettings` to manage environment variables (`DATABASE_URL`, `TELEGRAM_BOT_TOKEN`, `WEBHOOK_URL`).
5. **Docker & Containerization (`docker-compose.yml`):**
   * Build the Docker Compose setup for PostgreSQL and FastAPI services.

### Key Deliverables
* `src/main.py`
* `src/config.py`
* `src/api/webhook.py`
* `docker-compose.yml`
* `pyproject.toml`
