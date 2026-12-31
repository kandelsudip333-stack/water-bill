# Water Bill Payment Tracker

## Project Description

The Water Bill Payment Tracker is a Streamlit application for managing consumer water bills, calculating charges with a slab tariff, tracking payment status, searching records, and monitoring overdue payments.

## Problem Statement

Manual water bill management causes calculation mistakes, delayed payments, duplicate records, and lost history. This application stores records permanently in SQLite and provides an integrated dashboard and management workflow.

## Project Objectives

- Add, view, edit, and delete water bill records.
- Store consumer and payment data permanently.
- Calculate charges automatically using slab-based pricing.
- Track Paid, Unpaid, and Overdue statuses.
- Search and filter records.
- Summarize collections and pending amounts.

## Technologies Used

- Python
- Streamlit
- SQLite
- Pandas
- Pytest

## Features

- Dashboard with status and collection metrics.
- Pie chart for payment status distribution.
- Bar chart for consumer bill amounts.
- Add, edit, delete, search, and filter workflows.
- Automatic overdue status refresh.
- Paid status remains protected from date-based changes.
- Confirmed deletion with an explicit checkbox.
- Indian Rupee (₹) amount formatting.

## Database Structure

The database filename is exactly `waterbill.db`. It contains one table named `water_bills`:

| Column | Type | Description |
|---|---|---|
| id | INTEGER | Primary key |
| consumer_no | TEXT | Unique consumer number |
| consumer_name | TEXT | Consumer name |
| units | REAL | Units consumed |
| bill_amount | REAL | Calculated bill amount |
| due_date | TEXT | Due date in ISO format |
| status | TEXT | PAID, UNPAID, or OVERDUE |
| created_at | DATETIME | Record creation timestamp |
| paid_at | DATETIME | Optional payment timestamp |

## Bill Calculation Method

The application uses incremental slab pricing:

- 0–10 units: ₹5 per unit
- 11–20 units: ₹7 per unit
- 21–30 units: ₹10 per unit
- Above 30 units: ₹12 per unit

Example: 25 units = (10 × ₹5) + (10 × ₹7) + (5 × ₹10) = ₹170.

## Project Folder Structure

```text
Water_Bill_Payment_Tracker/
├── app.py
├── database.py
├── billing.py
├── requirements.txt
├── waterbill.db
├── README.md
├── prompts.txt
├── test_billing.py
├── test_database.py
├── .streamlit/
│   └── config.toml
└── screenshots/
    ├── dashboard.png
    ├── add_bill.png
    ├── view_bills.png
    └── manage_bills.png
```

## Installation

From the project directory in a terminal:

```powershell
py -m pip install -r requirements.txt
```

## Run the Application

```powershell
py -m streamlit run app.py
```

Alternatively:

```powershell
streamlit run app.py
```

Open `http://localhost:8501` when it appears.

## Test the Application

```powershell
py -m pytest -q
```

## Screenshots

The `screenshots/` folder is provided for application demonstration images:

- `dashboard.png`
- `add_bill.png`
- `view_bills.png`
- `manage_bills.png`

## Demonstration Guide

1. Open the Dashboard to verify calculated summary metrics and charts.
2. Use Add New Bill to create a bill and observe automatic slab calculation.
3. Open View All Bills to confirm that the record was saved.
4. Use Manage Bills to edit, mark paid, or delete a record.
5. Use Search Bills to test Consumer Number and Consumer Name searches with status filters.
6. Restart the application and verify that SQLite records remain available.

## Future Enhancements

- Export records and payment reports to CSV or PDF.
- Consumer account and receipt history.
- Email or SMS payment reminders.
- Multi-user authentication and role permissions.
- Cloud database deployment.
