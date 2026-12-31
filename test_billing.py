from datetime import date

import pytest

from billing import calculate_bill_amount, calculate_status


@pytest.mark.parametrize(
    ("units", "expected"),
    [
        (0, 0),
        (10, 50),
        (15, 85),
        (25, 170),
        (35, 280),
    ],
)
def test_slab_calculation(units, expected):
    assert calculate_bill_amount(units) == expected


def test_negative_units_are_rejected():
    with pytest.raises(ValueError):
        calculate_bill_amount(-1)


def test_overdue_status_is_derived_from_due_date():
    assert calculate_status("2026-01-01", "UNPAID", date(2026, 1, 2)) == "OVERDUE"
    assert calculate_status("2026-01-03", "UNPAID", date(2026, 1, 2)) == "UNPAID"


def test_paid_status_never_changes():
    assert calculate_status("2020-01-01", "PAID", date(2026, 1, 2)) == "PAID"
