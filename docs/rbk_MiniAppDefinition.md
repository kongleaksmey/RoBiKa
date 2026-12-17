# RoBiKa — Telegram Mini App (Frontend) Functional Definition

The **RoBiKa Telegram Mini App** serves as the primary administrative dashboard and configuration interface for Super Admins and managers. Built using **React 18+, Vite, and Tailwind CSS**, it is launched directly inside Telegram via WebApp `initData`, requiring zero external logins or password management.

---

## 1. Core Mini App Modules & Features

### A. Executive Dashboard & KPI Monitor
* **Real-time Overview Cards:** Displays summary metrics for the selected company/group:
  * Messages Received today
  * Valid Reports vs. Pending Reports
  * Validation Errors encountered
  * Google Sheets Export Status (`Success`, `Pending`, `Failed`)
* **Quick Navigation:** Quick links to jump to error queues, template management, or open the live Google Sheet workbook.

### B. Dynamic Template & Schema Manager (The Core Feature)
* **Custom Field Builder:** Allows Super Admins to define, add, reorder, or remove report fields on the fly (e.g., adding `Inventory Count` or `Customer Satisfaction Rating`).
* **Field Configuration:** For each field, admins can specify:
  * Field Label & Key
  * Data Type (`Text`, `Integer`, `Decimal`, `Date`, `Dropdown`)
  * Validation Rules (`Required/Optional`, `Min/Max values`)
* **Dynamic Header Sync Trigger:** When a template is updated, the Mini App triggers the backend synchronization protocol to automatically update Row 1 headers in the company's Google Sheet.

### C. Submission & Audit Log Viewer
* **Historical Report Feed:** Filterable table showing past daily submissions by date, employee, and status.
* **Payload Inspector:** Clickable rows to inspect raw submission JSON payloads alongside parsed structured data.

### D. Error Review & Exception Management Queue
* **Failed Report Table:** Displays submissions that triggered validation errors (`E001`–`E009`) or export failures (`E008`).
* **Admin Actions:** Admins can review error details, clear flags, or trigger manual export retries for failed Google Sheets syncs.

---

## 2. Technical & Styling Architecture
* **Authentication:** Seamlessly authenticates via Telegram WebApp `initData`, verifying the user's Telegram ID against registered Super Admins in PostgreSQL.
* **Isolated Styling (`frontend/src/styles/`):** All global styles, design system color tokens (`tokens.css`), and reusable component classes (`components.css`) are kept strictly separated from component logic to guarantee 100% visual consistency.
* **API Integration:** Connects asynchronously to the FastAPI backend REST endpoints (`/api/v1/admin/...`).
