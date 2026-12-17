# Individual Role Specification: Bet Sreypich
## Role: Google Sheets Integration & ETL Specialist

### Core Responsibilities
1. **Google Sheets API Integration (`src/services/exporter.py`):**
   * Integrate the `gspread` library and Google Sheets API service accounts.
   * Implement programmatic row appending (`worksheet.append_row`) with `USER_ENTERED` value formatting.
2. **Idempotent Export Queue & Retry Logic:**
   * Design the asynchronous export worker that processes `PENDING` reports from PostgreSQL.
   * Ensure stable report IDs prevent duplicate rows during network retries.
   * Implement exponential backoff for rate limits (`429`) and server errors (`503`), logging outcomes in `export_logs`.
3. **Midnight ETL & Reconciliation (Airflow / APScheduler):**
   * Write reconciliation scripts to check for missing employee submissions at midnight.
   * Aggregate daily/weekly summaries and log batch execution results.

### Key Deliverables
* `src/services/exporter.py`
* `src/etl/midnight_reconciliation.py`
* Google Service Account configuration guidelines
