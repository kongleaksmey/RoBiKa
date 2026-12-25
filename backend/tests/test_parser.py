from datetime import date

import pytest

from src.services.parser import parse_report_text
from src.services.validator import find_unknown_fields


def test_parse_report_text():
    report = parse_report_text(
        "REPORT\n"
        "Date: 2026-12-23\n"
        "Sales: 250.50\n"
        "Customers: 15\n"
        "Expenses: 40\n"
        "Problems: No issues"
    )

    assert report["report_date"] == date(2026, 12, 23)
    assert report["sales"] == 250.5
    assert report["customers"] == 15
    assert report["expenses"] == 40.0
    assert report["problems"] == "No issues"


def test_parse_report_text_requires_identifier():
    with pytest.raises(ValueError, match="E001"):
        parse_report_text("Date: 2026-12-23")


def test_parse_report_text_requires_fields():
    with pytest.raises(ValueError, match="E002"):
        parse_report_text("REPORT\nSales: 250")


def test_unknown_report_field():
    assert find_unknown_fields({"asd": 23}, {"sales", "customers"}) == ["asd"]
