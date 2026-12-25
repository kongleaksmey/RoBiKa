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

    if not fields.get("date"):
        raise ValueError("E002: Missing required field: date")

    try:
        report_date = date.fromisoformat(fields["date"])
    except ValueError:
        raise ValueError("E003: Invalid ISO date format.")

    result = {"report_date": report_date}
    for key, value in fields.items():
        if key == "date":
            continue
        normalized_key = "_".join(key.lower().split())
        try:
            if "." in value:
                result[normalized_key] = float(Decimal(value))
            else:
                result[normalized_key] = int(value)
        except (ValueError, InvalidOperation):
            result[normalized_key] = value
    return result
