import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Iterable

from billing import calculate_bill_amount, calculate_status


DATABASE_PATH = "waterbill.db"


class WaterBillDatabase:
    def __init__(self, db_path: str = DATABASE_PATH) -> None:
        self.db_path = str(db_path)
        Path(self.db_path).parent.mkdir(parents=True, exist_ok=True)
        self.initialize()

    def connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.db_path)
        connection.row_factory = sqlite3.Row
        return connection

    def initialize(self) -> None:
        with self.connect() as connection:
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS water_bills (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    consumer_no TEXT UNIQUE NOT NULL,
                    consumer_name TEXT NOT NULL,
                    units REAL NOT NULL,
                    bill_amount REAL NOT NULL,
                    due_date TEXT NOT NULL,
                    status TEXT NOT NULL,
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                    paid_at DATETIME
                )
                """
            )

    def refresh_statuses(self) -> None:
        with self.connect() as connection:
            rows = connection.execute(
                "SELECT id, due_date, status FROM water_bills"
            ).fetchall()
            for row in rows:
                status = calculate_status(row["due_date"], row["status"])
                if status != row["status"]:
                    connection.execute(
                        "UPDATE water_bills SET status = ? WHERE id = ?",
                        (status, row["id"]),
                    )

    def consumer_number_exists(self, consumer_no: str, exclude_id: int | None = None) -> bool:
        query = "SELECT 1 FROM water_bills WHERE consumer_no = ?"
        parameters: list[object] = [consumer_no]
        if exclude_id is not None:
            query += " AND id != ?"
            parameters.append(exclude_id)
        with self.connect() as connection:
            return connection.execute(query, parameters).fetchone() is not None

    def add_bill(
        self,
        consumer_no: str,
        consumer_name: str,
        units: float,
        due_date: str,
    ) -> int:
        bill_amount = calculate_bill_amount(units)
        status = calculate_status(due_date, "UNPAID")
        with self.connect() as connection:
            cursor = connection.execute(
                """
                INSERT INTO water_bills
                    (consumer_no, consumer_name, units, bill_amount, due_date, status)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (consumer_no, consumer_name, units, bill_amount, due_date, status),
            )
            return int(cursor.lastrowid)

    def get_all_bills(self) -> list[dict]:
        self.refresh_statuses()
        with self.connect() as connection:
            rows = connection.execute(
                "SELECT * FROM water_bills ORDER BY due_date ASC, id DESC"
            ).fetchall()
            return [dict(row) for row in rows]

    def get_bill(self, bill_id: int) -> dict | None:
        self.refresh_statuses()
        with self.connect() as connection:
            row = connection.execute(
                "SELECT * FROM water_bills WHERE id = ?", (bill_id,)
            ).fetchone()
            return dict(row) if row else None

    def update_bill(
        self,
        bill_id: int,
        consumer_no: str,
        consumer_name: str,
        units: float,
        due_date: str,
    ) -> None:
        bill_amount = calculate_bill_amount(units)
        current = self.get_bill(bill_id)
        if current is None:
            raise ValueError("The selected water bill no longer exists.")
        status = calculate_status(due_date, current["status"])
        paid_at = current["paid_at"] if status == "PAID" else None
        with self.connect() as connection:
            connection.execute(
                """
                UPDATE water_bills
                SET consumer_no = ?, consumer_name = ?, units = ?,
                    bill_amount = ?, due_date = ?, status = ?, paid_at = ?
                WHERE id = ?
                """,
                (
                    consumer_no,
                    consumer_name,
                    units,
                    bill_amount,
                    due_date,
                    status,
                    paid_at,
                    bill_id,
                ),
            )

    def delete_bill(self, bill_id: int) -> None:
        with self.connect() as connection:
            connection.execute("DELETE FROM water_bills WHERE id = ?", (bill_id,))

    def mark_paid(self, bill_id: int) -> None:
        with self.connect() as connection:
            connection.execute(
                """
                UPDATE water_bills
                SET status = 'PAID', paid_at = ?
                WHERE id = ?
                """,
                (datetime.now().isoformat(timespec="seconds"), bill_id),
            )

    def search_and_filter(
        self, search_query: str = "", status_filter: str = "All Records"
    ) -> list[dict]:
        records = self.get_all_bills()
        query = search_query.strip().lower()
        filtered = [
            record
            for record in records
            if not query
            or query in record["consumer_no"].lower()
            or query in record["consumer_name"].lower()
        ]
        if status_filter != "All Records":
            filtered = [
                record
                for record in filtered
                if record["status"] == status_filter.upper()
            ]
        return filtered

    def get_summary(self) -> dict:
        records = self.get_all_bills()
        paid = [record for record in records if record["status"] == "PAID"]
        unpaid = [record for record in records if record["status"] == "UNPAID"]
        overdue = [record for record in records if record["status"] == "OVERDUE"]
        return {
            "total_bills": len(records),
            "paid_bills": len(paid),
            "unpaid_bills": len(unpaid),
            "overdue_bills": len(overdue),
            "total_consumers": len({record["consumer_no"] for record in records}),
            "collected_amount": round(sum(record["bill_amount"] for record in paid), 2),
            "pending_amount": round(
                sum(record["bill_amount"] for record in unpaid + overdue), 2
            ),
        }
