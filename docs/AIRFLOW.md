# RoBiKa Apache Airflow

The complete local stack includes PostgreSQL, FastAPI, the React frontend, a durable export worker,
and Apache Airflow.

## Start

Copy `.env.example` to `.env`, set strong passwords/secrets, then run:

```powershell
docker compose up --build
```

Open:

- Frontend: `http://localhost:3000`
- FastAPI: `http://localhost:8000/docs`
- Airflow: `http://localhost:8080`

The default local Airflow credentials come from `AIRFLOW_ADMIN_USERNAME` and
`AIRFLOW_ADMIN_PASSWORD` (defaults in `.env.example`: `admin` / `admin`; change before use).

## Reconciliation DAG

DAG ID:

```text
robika_midnight_reconciliation
```

Schedule:

```text
0 0 * * *
```

Timezone:

```text
Asia/Phnom_Penh
```

The DAG extracts reports for the completed reporting date, reconciles active employees per company,
calculates daily aggregates and compliance, creates ISO-week summaries, calls the backend export retry
endpoint, and persists reconciliation audit runs.

Manual runs are supported from the Airflow UI. For a demo, trigger the DAG manually and inspect task
logs and PostgreSQL reconciliation tables.

## PostgreSQL verification

```sql
SELECT * FROM daily_reconciliation ORDER BY processing_date DESC, company_id;
SELECT * FROM weekly_reconciliation ORDER BY year DESC, week DESC;
SELECT * FROM reconciliation_runs ORDER BY started_at DESC;
```

## Export worker

Validated reports are also enqueued in `export_jobs`. The `export-worker` service polls pending jobs and
uses the same Google Sheets exporter as the API. Airflow additionally calls
`POST /api/v1/exports/retry` for eligible failed exports.

## Credentials

Set Google credentials in the backend/export-worker environment using
`GOOGLE_SERVICE_ACCOUNT_JSON` or `GOOGLE_SERVICE_ACCOUNT_FILE`. Never commit credentials.
