import sqlite3

import pytest

from database import WaterBillDatabase


@pytest.fixture
def database(tmp_path):
    return WaterBillDatabase(str(tmp_path / "waterbill.db"))


def test_add_view_edit_delete_and_persistence(database, tmp_path):
    bill_id = database.add_bill("WB-101", "Ada", 25, "2099-12-31")

    records = database.get_all_bills()
    assert len(records) == 1
    assert records[0]["consumer_no"] == "WB-101"
    assert records[0]["bill_amount"] == 170

    database.update_bill(bill_id, "WB-102", "Ada Updated", 35, "2099-12-31")
    updated = database.get_bill(bill_id)
    assert updated["consumer_no"] == "WB-102"
    assert updated["consumer_name"] == "Ada Updated"
    assert updated["bill_amount"] == 280

    database.delete_bill(bill_id)
    assert database.get_all_bills() == []


def test_duplicate_consumer_number_is_validated(database):
    database.add_bill("WB-101", "Ada", 10, "2099-12-31")
    assert database.consumer_number_exists("WB-101")

    with pytest.raises(sqlite3.IntegrityError):
        database.add_bill("WB-101", "Grace", 12, "2099-12-31")


def test_mark_paid_and_summary(database):
    bill_id = database.add_bill("WB-101", "Ada", 25, "2099-12-31")
    database.mark_paid(bill_id)

    bill = database.get_bill(bill_id)
    summary = database.get_summary()
    assert bill["status"] == "PAID"
    assert bill["paid_at"] is not None
    assert summary["paid_bills"] == 1
    assert summary["collected_amount"] == 170
    assert summary["pending_amount"] == 0


def test_search_and_status_filter(database):
    database.add_bill("WB-101", "Ada Lovelace", 10, "2099-12-31")
    database.add_bill("WB-202", "Grace Hopper", 20, "2099-12-31")

    assert len(database.search_and_filter("Ada")) == 1
    assert len(database.search_and_filter("WB-202")) == 1
    assert len(database.search_and_filter(status_filter="Unpaid")) == 2
