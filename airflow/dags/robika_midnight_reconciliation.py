import json
import os
import urllib.request
from datetime import datetime, timedelta
from decimal import Decimal

import psycopg
from airflow import DAG
from airflow.operators.python import PythonOperator


def robika_dsn():
    dsn = os.getenv("ROBIKA_DATABASE_URL", "")
    if dsn.startswith("postgresql+asyncpg://"):
        dsn = dsn.replace("postgresql+asyncpg://", "postgresql://", 1)
    if not dsn:
        raise RuntimeError("ROBIKA_DATABASE_URL is required")
    return dsn


def processing_date(**context):
    logical_date = context["data_interval_end"]
    return (logical_date.date() - timedelta(days=1)).isoformat()


def run_sql(sql, params=None, fetch=False):
    with psycopg.connect(robika_dsn()) as conn:
        with conn.cursor() as cur:
            cur.execute(sql, params)
            return cur.fetchall() if fetch else None


def extract_reports(**context):
    date = processing_date(**context)
    context["ti"].xcom_push(key="processing_date", value=date)
    rows = run_sql(
        """
        SELECT r.id, r.company_id, r.employee_id, r.report_date, r.data
        FROM reports r
        JOIN telegram_groups g ON g.id = r.group_id
        WHERE r.report_date = %s
        """,
        (date,),
        fetch=True,
    )
    return len(rows)


def reconcile_companies(**context):
    date = context["ti"].xcom_pull(task_ids="extract_reports", key="processing_date")
    dag_run_id = context["run_id"]
    companies = run_sql(
        "SELECT id FROM companies ORDER BY id",
        fetch=True,
    )
    for (company_id,) in companies:
        expected = run_sql(
            """
            SELECT COUNT(*) FROM employees
            WHERE company_id = %s AND COALESCE(is_active, TRUE)
            """,
            (company_id,),
            fetch=True,
        )[0][0]
        submitted_rows = run_sql(
            """
            SELECT COUNT(DISTINCT r.employee_id)
            FROM reports r
            JOIN telegram_groups g ON g.id = r.group_id
            WHERE g.company_id = %s AND r.report_date = %s
            """,
            (company_id, date),
            fetch=True,
        )
        submitted = submitted_rows[0][0]
        missing = max(expected - submitted, 0)
        compliance = (Decimal(submitted) / Decimal(expected) * Decimal(100)) if expected else Decimal(0)

        run_sql(
            """
            INSERT INTO daily_reconciliation (
              company_id, processing_date, expected_employees, submitted_employees,
              missing_employees, compliance_percentage, dag_run_id, report_count
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s,
              (SELECT COUNT(*) FROM reports r JOIN telegram_groups g ON g.id=r.group_id
               WHERE g.company_id=%s AND r.report_date=%s))
            ON CONFLICT (company_id, processing_date) DO UPDATE SET
              expected_employees=EXCLUDED.expected_employees,
              submitted_employees=EXCLUDED.submitted_employees,
              missing_employees=EXCLUDED.missing_employees,
              compliance_percentage=EXCLUDED.compliance_percentage,
              dag_run_id=EXCLUDED.dag_run_id,
              report_count=EXCLUDED.report_count,
              updated_at=CURRENT_TIMESTAMP
            """,
            (company_id, date, expected, submitted, missing, compliance, dag_run_id, company_id, date),
        )


def calculate_aggregates(**context):
    date = context["ti"].xcom_pull(task_ids="extract_reports", key="processing_date")
    dag_run_id = context["run_id"]
    run_sql(
        """
        UPDATE daily_reconciliation d SET
          total_sales = COALESCE((
            SELECT SUM(CASE WHEN r.data->>'sales' ~ '^[-+]?[0-9]*\\.?[0-9]+$'
                            THEN (r.data->>'sales')::numeric ELSE 0 END)
            FROM reports r JOIN telegram_groups g ON g.id=r.group_id
            WHERE g.company_id=d.company_id AND r.report_date=d.processing_date
          ), 0),
          total_customers = COALESCE((
            SELECT SUM(CASE WHEN r.data->>'customers' ~ '^[-+]?[0-9]+$'
                            THEN (r.data->>'customers')::integer ELSE 0 END)
            FROM reports r JOIN telegram_groups g ON g.id=r.group_id
            WHERE g.company_id=d.company_id AND r.report_date=d.processing_date
          ), 0),
          total_expenses = COALESCE((
            SELECT SUM(CASE WHEN r.data->>'expenses' ~ '^[-+]?[0-9]*\\.?[0-9]+$'
                            THEN (r.data->>'expenses')::numeric ELSE 0 END)
            FROM reports r JOIN telegram_groups g ON g.id=r.group_id
            WHERE g.company_id=d.company_id AND r.report_date=d.processing_date
          ), 0),
          dag_run_id = %s
        WHERE d.processing_date = %s
        """,
        (dag_run_id, date),
    )


def weekly_summaries(**context):
    date = context["ti"].xcom_pull(task_ids="extract_reports", key="processing_date")
    dag_run_id = context["run_id"]
    run_sql(
        """
        INSERT INTO weekly_reconciliation (
          company_id, year, week, report_count, submitted_employees,
          total_sales, total_customers, total_expenses, dag_run_id
        )
        SELECT d.company_id,
               EXTRACT(ISOYEAR FROM d.processing_date)::integer,
               EXTRACT(WEEK FROM d.processing_date)::integer,
               COALESCE(SUM(d.report_count), 0),
               COALESCE(MAX(d.submitted_employees), 0),
               COALESCE(SUM(d.total_sales), 0),
               COALESCE(SUM(d.total_customers), 0),
               COALESCE(SUM(d.total_expenses), 0),
               %s
        FROM daily_reconciliation d
        WHERE d.processing_date >= DATE_TRUNC('week', %s::date)::date
          AND d.processing_date < DATE_TRUNC('week', %s::date)::date + INTERVAL '7 days'
        GROUP BY d.company_id, EXTRACT(ISOYEAR FROM d.processing_date), EXTRACT(WEEK FROM d.processing_date)
        ON CONFLICT (company_id, year, week) DO UPDATE SET
          report_count=EXCLUDED.report_count,
          submitted_employees=EXCLUDED.submitted_employees,
          total_sales=EXCLUDED.total_sales,
          total_customers=EXCLUDED.total_customers,
          total_expenses=EXCLUDED.total_expenses,
          dag_run_id=EXCLUDED.dag_run_id
        """,
        (dag_run_id, date, date),
    )


def audit_runs(**context):
    date = context["ti"].xcom_pull(task_ids="extract_reports", key="processing_date")
    dag_run_id = context["run_id"]
    retry_results = context["ti"].xcom_pull(
        task_ids="retry_failed_google_sheets_exports",
        key="export_retry_results",
    ) or {}
    retry_json = json.dumps(retry_results)
    companies = run_sql("SELECT id FROM companies", fetch=True)
    for (company_id,) in companies:
        row = run_sql(
            """
            SELECT report_count, missing_employees
            FROM daily_reconciliation
            WHERE company_id=%s AND processing_date=%s
            """,
            (company_id, date),
            fetch=True,
        )
        reports, missing = row[0] if row else (0, 0)
        run_sql(
            """
            INSERT INTO reconciliation_runs (
              dag_run_id, company_id, processing_date, status, reports_processed,
              missing_submissions, export_retry_results, completed_at
            )
            VALUES (%s,%s,%s,'SUCCESS',%s,%s,%s::jsonb,CURRENT_TIMESTAMP)
            ON CONFLICT (dag_run_id, company_id, processing_date) DO UPDATE SET
              status='SUCCESS', reports_processed=EXCLUDED.reports_processed,
              missing_submissions=EXCLUDED.missing_submissions,
              export_retry_results=EXCLUDED.export_retry_results,
              completed_at=CURRENT_TIMESTAMP
            """,
            (dag_run_id, company_id, date, reports, missing, retry_json),
        )


def retry_failed_exports(**context):
    backend_url = os.getenv("ROBIKA_BACKEND_URL", "http://backend:8000").rstrip("/")
    request = urllib.request.Request(
        f"{backend_url}/api/v1/exports/retry",
        data=json.dumps({"max_attempts": int(os.getenv("EXPORT_MAX_ATTEMPTS", "5"))}).encode(),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=300) as response:
        payload = json.loads(response.read().decode())
    context["ti"].xcom_push(key="export_retry_results", value=payload)
    return payload


default_args = {"owner": "robika", "retries": 1, "retry_delay": timedelta(minutes=5)}

with DAG(
    dag_id="robika_midnight_reconciliation",
    start_date=datetime(2026, 1, 1),
    schedule="0 0 * * *",
    catchup=False,
    default_args=default_args,
    tags=["robika", "reconciliation"],
) as dag:
    extract = PythonOperator(task_id="extract_reports", python_callable=extract_reports)
    reconcile = PythonOperator(task_id="check_missing_and_compliance", python_callable=reconcile_companies)
    aggregate = PythonOperator(task_id="calculate_daily_aggregates", python_callable=calculate_aggregates)
    weekly = PythonOperator(task_id="generate_weekly_summaries", python_callable=weekly_summaries)
    retry_exports = PythonOperator(
        task_id="retry_failed_google_sheets_exports",
        python_callable=retry_failed_exports,
    )
    audit = PythonOperator(task_id="persist_reconciliation_audit", python_callable=audit_runs)

    extract >> reconcile >> aggregate >> weekly >> retry_exports >> audit
