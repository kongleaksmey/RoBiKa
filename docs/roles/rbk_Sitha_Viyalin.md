# Individual Role Specification: Sitha Viyalin
## Role: QA, Testing & Admin Dashboard Lead

### Core Responsibilities
1. **Testing Suite (`tests/`):**
   * Write comprehensive unit tests for the Pydantic validation engine (`test_validator.py`).
   * Write integration tests for FastAPI webhooks and database persistence (`test_webhook.py`).
   * Mock Telegram bot interactions and Google Sheets API calls using `pytest-mock` and `respx`.
2. **Super Admin API Endpoints (`src/api/admin.py`):**
   * Build REST endpoints for monitoring messages received, valid reports, validation errors, and pending exports.
   * Provide endpoints for admins to inspect raw submissions, review errors, and trigger manual export retries.
3. **CI/CD Pipeline & Code Quality:**
   * Configure GitHub Actions workflow for automated linting (`flake8`/`black`) and test execution (`pytest`).
   * Ensure test coverage reporting.

### Key Deliverables
* `tests/test_validator.py`
* `tests/test_webhook.py`
* `src/api/admin.py`
* `.github/workflows/ci.yml`
