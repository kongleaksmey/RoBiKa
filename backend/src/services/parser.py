from datetime import date
from decimal import Decimal, InvalidOperation

def parse_report_text(message_text: str):
    """
    Parses a standardized text report message line by line.
    Example input:
    REPORT
    Date: 2026-12-22
    Sales: 250
    Customers: 15
    Expenses: 40
    Problems: No issues
    """
    lines = message_text.strip().splitlines()
    if not lines or not lines[0].strip().startswith("REPORT"):
        raise ValueError("E001: Missing REPORT identifier at the start of the message.")

    fields = {}
    for line in lines[1:]:
        if ":" not in line:
            continue
        key, value = line.split(":", 1)
        fields[key.strip().lower()] = value.strip()

    required_fields = ["date", "sales", "customers", "expenses", "problems"]
    missing = [f for f in required_fields if not fields.get(f)]

    if missing:
        raise ValueError(f"E002: Missing required fields: {', '.join(missing)}")

    try:
        report_date = date.fromisoformat(fields["date"])
        sales = Decimal(fields["sales"])
        customers = int(fields["customers"])
        expenses = Decimal(fields["expenses"])
    except (ValueError, InvalidOperation):
        raise ValueError("E003: Invalid data type or numeric format in Date, Sales, Customers, or Expenses.")

    return {
        "report_date": report_date.isoformat(),
        "sales": float(sales),
        "customers": customers,
        "expenses": float(expenses),
        "problems": fields["problems"]
    }
