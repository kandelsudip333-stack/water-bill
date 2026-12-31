from datetime import date


def calculate_bill_amount(units: float) -> float:
    """Calculate a water bill using incremental slab pricing."""
    if units < 0:
        raise ValueError("Units consumed cannot be negative.")

    amount = 0.0

    if units <= 10:
        amount += units * 5
    else:
        amount += 10 * 5
        remaining = units - 10

        if remaining <= 10:
            amount += remaining * 7
        else:
            amount += 10 * 7
            remaining -= 10

            if remaining <= 10:
                amount += remaining * 10
            else:
                amount += 10 * 10
                remaining -= 10
                amount += remaining * 12

    return round(amount, 2)


def calculate_status(due_date: str, current_status: str, today: date | None = None) -> str:
    """Keep PAID unchanged and derive UNPAID/OVERDUE from the due date."""
    if current_status == "PAID":
        return "PAID"

    reference_date = today or date.today()
    due = date.fromisoformat(due_date)
    return "OVERDUE" if due < reference_date else "UNPAID"
