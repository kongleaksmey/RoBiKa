# RoBiKa — Report Lifecycle, Employee Updates, and Controlled Bidirectional Sync

This document details RoBiKa's core operational rules: **how employees view and update their daily report status**, and **how RoBiKa manages controlled bidirectional synchronization between Google Sheets and PostgreSQL**.

---

## 1. Employee Report Lifecycle & Updates (`/today` & `/update`)

RoBiKa supports a full pre-midnight reporting lifecycle so employees are never permanently locked out of correcting mistakes:

* **Checking Status (`/today`):**
  * When an employee sends `/today`, RoBiKa queries the PostgreSQL database (`reports` table) for their record associated with the current date (`report_date = CURRENT_DATE`).
  * The bot responds with their exact status: `PENDING`, `VALIDATED`, or `EXPORTED`, along with a timestamp.
* **Updating a Report (`/update`):**
  * If company policy allows edits before midnight, employees can invoke `/update`.
  * RoBiKa loads their existing report into the state machine wizard, allowing them to adjust values (e.g., correcting sales figures or customer counts).
  * Upon confirmation, PostgreSQL updates the report row (updating `updated_at` and keeping the stable report UUID), and the asynchronous export worker pushes the updated row to Google Sheets, overwriting or updating the previous export.

---

## 2. Controlled Bidirectional Synchronization (Google Sheets ⇄ PostgreSQL)

While PostgreSQL remains the **Single Source of Truth**, RoBiKa implements a **Controlled Bidirectional Synchronization** architecture. This allows authorized administrators to edit specific report cells directly inside Google Sheets without compromising database integrity.

### A. Core Architecture Flow (Sheets → PostgreSQL)
1. **Admin Edits Cell:** An authorized Super Admin modifies a metric (e.g., Sales or Expenses) directly in the company's Google Sheet.
2. **Google Apps Script (`onEdit`):** An installed Apps Script trigger detects the cell modification, captures the row, column, old value, new value, and hidden Report UUID.
3. **Authenticated Webhook:** Apps Script sends an encrypted HTTPS POST request to the FastAPI backend (`POST /api/v1/sheets/changes`).
4. **FastAPI & Pydantic Validation:** The backend authenticates the request, verifies RBAC, and runs the new value through RoBiKa's Pydantic validation engine.
5. **PostgreSQL Commit & Audit Log:** If valid, PostgreSQL updates the report record and logs the modification in the `report_change_logs` audit table.
6. **Sync Confirmation:** FastAPI confirms success back to Google Sheets, updating sync status.

---

## 3. Key Technical Safeguards

* **Stable Report UUIDs:** Reports are never identified by row numbers (which break when spreadsheets are sorted). Every row includes a hidden `report_uuid` column used to map directly to PostgreSQL records.
* **Protected vs. Editable Columns:** 
  * *Allowed (Editable):* Sales, Customers, Expenses, Problems.
  * *Protected (System Only):* Employee name, Report date, Report UUID, Sync status.
* **Loop Prevention:** Apps Script `onEdit` does not trigger when changes are made via API calls, preventing infinite synchronization loops.
* **Audit Trail (`report_change_logs`):** Every successful or rejected modification is recorded with previous value, new value, editor identity, timestamp, and source (`GOOGLE_SHEETS`).
* **Conflict Resolution:** Concurrent edits are managed using record versioning and optimistic locking.

---

## 4. Dynamic Template Evolution & Automated Header Sync

When Super Admins need to add new reporting columns (e.g., adding `Inventory Count`):
1. The admin uses the **Dynamic Template Builder** in the Admin Dashboard/Mini App to add a new `template_field`.
2. RoBiKa updates the `template_fields` table in PostgreSQL and increments the template version.
3. When the next report export runs, RoBiKa's **Header Reconciliation Protocol** automatically inspects Row 1 of the target Google Sheet worksheet and appends the new column header dynamically.
