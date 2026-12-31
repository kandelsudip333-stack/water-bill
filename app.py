import re
import sqlite3
from datetime import date

import pandas as pd
import streamlit as st

from billing import calculate_bill_amount
from database import DATABASE_PATH, WaterBillDatabase


st.set_page_config(
    page_title="Water Bill Payment Tracker",
    page_icon=":material/water_drop:",
    layout="wide",
)


db = WaterBillDatabase(DATABASE_PATH)


def inr(amount: float) -> str:
    return f"₹{amount:,.2f}"


def validate_consumer_no(value: str) -> str | None:
    value = value.strip()
    if not value:
        return "Consumer Number is required."
    if not re.fullmatch(r"[A-Za-z0-9-]+", value):
        return "Consumer Number may contain only letters, numbers, and hyphens."
    return None


def records_dataframe(records: list[dict]) -> pd.DataFrame:
    if not records:
        return pd.DataFrame(
            columns=[
                "Consumer Number",
                "Consumer Name",
                "Units Consumed",
                "Bill Amount",
                "Due Date",
                "Payment Status",
            ]
        )

    return pd.DataFrame(
        {
            "Consumer Number": [record["consumer_no"] for record in records],
            "Consumer Name": [record["consumer_name"] for record in records],
            "Units Consumed": [round(record["units"], 2) for record in records],
            "Bill Amount": [inr(record["bill_amount"]) for record in records],
            "Due Date": [record["due_date"] for record in records],
            "Payment Status": [record["status"].title() for record in records],
        }
    )


with st.sidebar:
    st.markdown("### :material/water_drop: WaterBill")
    st.caption("Payment management")
    section = st.radio(
        "Navigation",
        ["Dashboard", "Add New Bill", "View All Bills", "Manage Bills", "Search Bills"],
        label_visibility="collapsed",
        key="navigation",
    )
    st.divider()
    st.caption("Database: waterbill.db")


st.title("WATER BILL PAYMENT TRACKER", anchor=False)
st.caption("Manage consumers, charges, payments, and overdue records")


if section == "Dashboard":
    summary = db.get_summary()

    metric_columns = st.columns(3)
    metric_columns[0].metric(
        "Total water bills",
        summary["total_bills"],
        border=True,
    )
    metric_columns[1].metric(
        "Paid bills",
        summary["paid_bills"],
        border=True,
    )
    metric_columns[2].metric(
        "Unpaid bills",
        summary["unpaid_bills"],
        border=True,
    )

    metric_columns = st.columns(3)
    metric_columns[0].metric(
        "Overdue bills",
        summary["overdue_bills"],
        border=True,
    )
    metric_columns[1].metric(
        "Total collected",
        inr(summary["collected_amount"]),
        border=True,
    )
    metric_columns[2].metric(
        "Total pending",
        inr(summary["pending_amount"]),
        border=True,
    )

    st.caption(
        f"{summary['total_consumers']} unique consumer records "
        "are currently stored."
    )

    chart_col, table_col = st.columns([1, 1])
    with chart_col:
        with st.container(border=True):
            st.subheader("Payment status")
            pie_data = pd.DataFrame(
                {
                    "Status": ["Paid", "Unpaid", "Overdue"],
                    "Count": [
                        summary["paid_bills"],
                        summary["unpaid_bills"],
                        summary["overdue_bills"],
                    ],
                }
            )
            if summary["total_bills"]:
                st.echarts_chart(
                    {
                        "tooltip": {"trigger": "item"},
                        "legend": {"bottom": "0"},
                        "dataset": {"source": pie_data},
                        "series": [
                            {
                                "type": "pie",
                                "radius": ["38%", "68%"],
                                "encode": {"itemName": "Status", "value": "Count"},
                            }
                        ],
                    },
                    alt="Payment status distribution across all water bills",
                )
            else:
                st.info("Add a bill to see the payment status chart.")

    with table_col:
        with st.container(border=True):
            st.subheader("Recent water bills")
            recent = db.get_all_bills()[:5]
            st.dataframe(
                records_dataframe(recent),
                hide_index=True,
                alt="Five most recent water bill records",
            )

    with st.container(border=True):
        st.subheader("Bill amounts")
        all_records = db.get_all_bills()
        if all_records:
            amount_data = pd.DataFrame(
                {
                    "Consumer": [record["consumer_name"] for record in all_records],
                    "Bill Amount": [record["bill_amount"] for record in all_records],
                }
            )
            st.echarts_chart(
                {
                    "tooltip": {"trigger": "axis", "valueFormatter": "dollar"},
                    "dataset": {"source": amount_data},
                    "xAxis": {"type": "category", "axisLabel": {"rotate": 25}},
                    "yAxis": {"type": "value"},
                    "series": [{"type": "bar", "encode": {"x": "Consumer", "y": "Bill Amount"}}],
                },
                alt="Water bill amounts by consumer",
            )
        else:
            st.info("No bill amounts are available yet.")


elif section == "Add New Bill":
    st.subheader("Add a new water bill")
    with st.container(border=True):
        with st.form("add_bill_form", clear_on_submit=True):
            consumer_no = st.text_input(
                "Consumer Number",
                placeholder="e.g. WB-1001",
                key="add_consumer_no",
            )
            consumer_name = st.text_input(
                "Consumer Name",
                placeholder="Full consumer name",
                key="add_consumer_name",
            )
            units = st.number_input(
                "Units Consumed",
                min_value=0.0,
                step=1.0,
                value=0.0,
                format="%.2f",
                key="add_units",
            )
            due_date = st.date_input(
                "Due Date",
                value=date.today(),
                key="add_due_date",
            )

            st.caption(f"Calculated bill amount: {inr(calculate_bill_amount(float(units)))}")
            submitted = st.form_submit_button(
                "Add Bill",
                icon=":material/add:",
                type="primary",
                width="stretch",
            )

        if submitted:
            consumer_no_error = validate_consumer_no(consumer_no)
            if consumer_no_error:
                st.error(consumer_no_error)
            elif not consumer_name.strip():
                st.error("Consumer Name is required.")
            elif units < 0:
                st.error("Units Consumed must be a non-negative number.")
            elif db.consumer_number_exists(consumer_no.strip()):
                st.error("A bill with this Consumer Number already exists.")
            else:
                try:
                    db.add_bill(
                        consumer_no.strip(),
                        consumer_name.strip(),
                        float(units),
                        due_date.isoformat(),
                    )
                    st.success("Water bill added successfully.")
                    st.rerun()
                except sqlite3.IntegrityError:
                    st.error("A bill with this Consumer Number already exists.")


elif section == "View All Bills":
    st.subheader("All water bill records")
    records = db.get_all_bills()
    if records:
        st.dataframe(
            records_dataframe(records),
            hide_index=True,
            height=420,
            alt="Complete table of water bill records",
        )
    else:
        st.info("No water bill records have been added.")


elif section == "Manage Bills":
    st.subheader("Manage water bills")
    records = db.get_all_bills()
    if not records:
        st.info("Add a bill before using bill management.")
    else:
        choices = {
            f"{record['consumer_no']} - {record['consumer_name']}": record
            for record in records
        }
        selected_label = st.selectbox(
            "Select Water Bill",
            list(choices),
            key="manage_selected_bill",
        )
        selected = choices[selected_label]

        tab_edit, tab_payment, tab_delete = st.tabs(
            ["Edit details", "Payment", "Delete"]
        )

        with tab_edit:
            with st.form("edit_bill_form"):
                edit_consumer_no = st.text_input(
                    "Consumer Number",
                    value=selected["consumer_no"],
                )
                edit_consumer_name = st.text_input(
                    "Consumer Name",
                    value=selected["consumer_name"],
                )
                edit_units = st.number_input(
                    "Units Consumed",
                    min_value=0.0,
                    step=1.0,
                    value=float(selected["units"]),
                    format="%.2f",
                    key="edit_units",
                )
                edit_due_date = st.date_input(
                    "Due Date",
                    value=date.fromisoformat(selected["due_date"]),
                    key="edit_due_date",
                )
                st.caption(
                    f"Recalculated bill amount: "
                    f"{inr(calculate_bill_amount(float(edit_units)))}"
                )
                edit_submitted = st.form_submit_button(
                    "Save Changes",
                    icon=":material/save:",
                    type="primary",
                )

            if edit_submitted:
                consumer_no_error = validate_consumer_no(edit_consumer_no)
                if consumer_no_error:
                    st.error(consumer_no_error)
                elif not edit_consumer_name.strip():
                    st.error("Consumer Name is required.")
                elif edit_units < 0:
                    st.error("Units Consumed must be a non-negative number.")
                elif db.consumer_number_exists(
                    edit_consumer_no.strip(), exclude_id=selected["id"]
                ):
                    st.error("This Consumer Number is already in use.")
                else:
                    try:
                        db.update_bill(
                            selected["id"],
                            edit_consumer_no.strip(),
                            edit_consumer_name.strip(),
                            float(edit_units),
                            edit_due_date.isoformat(),
                        )
                        st.success("Water bill updated successfully.")
                        st.rerun()
                    except ValueError as error:
                        st.error(str(error))

        with tab_payment:
            st.write(f"Current status: **{selected['status']}**")
            if selected["status"] == "PAID":
                st.success("This bill is already marked as paid.")
            elif st.button(
                "Mark as Paid",
                icon=":material/check_circle:",
                type="primary",
                key=f"mark_paid_{selected['id']}",
            ):
                db.mark_paid(selected["id"])
                st.success("Payment status updated to Paid.")
                st.rerun()

        with tab_delete:
            st.warning("Deletion permanently removes this water bill.")
            confirmed = st.checkbox(
                "I confirm that I want to delete this record",
                key=f"confirm_delete_{selected['id']}",
            )
            if st.button(
                "Delete Bill",
                icon=":material/delete:",
                type="primary",
                disabled=not confirmed,
                key=f"delete_{selected['id']}",
            ):
                db.delete_bill(selected["id"])
                st.success("Water bill deleted successfully.")
                st.rerun()


elif section == "Search Bills":
    st.subheader("Search and filter bills")
    with st.container(horizontal=True, vertical_alignment="bottom"):
        search_query = st.text_input(
            "Search",
            placeholder="Consumer Number or Name",
            type="search",
            key="search_query",
        )
        status_filter = st.segmented_control(
            "Payment Status",
            ["All Records", "Paid", "Unpaid", "Overdue"],
            default="All Records",
            key="status_filter",
        )

    results = db.search_and_filter(search_query, status_filter)
    st.caption(f"{len(results)} matching record(s)")
    if results:
        st.dataframe(
            records_dataframe(results),
            hide_index=True,
            height=420,
            alt="Water bills matching the search and payment status filters",
        )
    else:
        st.info("No bills match the current search and filter.")
