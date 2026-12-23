import streamlit as st
import pandas as pd


def show_transactions(orders, payments):

    search = st.text_input(
        "Search by order ID or merchant name"
    )

    statuses = st.multiselect(
        "Order status",
        sorted(orders["order_status"].unique())
    )

    results = orders.copy()

    if search:
        results = results[
            results["order_id"].astype(str).str.contains(
                search, regex=False
            )
            |
            results["merchant_name"].str.contains(
                search, case=False, regex=False
            )
        ]

    if statuses:
        results = results[
            results["order_status"].isin(statuses)
        ]

    st.caption(f"{len(results):,} matching orders")

    columns = [
        "order_id",
        "merchant_name",
        "industry",
        "order_date",
        "order_amount",
        "order_status",
        "attempts"
    ]

    display = results[columns].sort_values(
        "order_date", ascending=False
    )

    st.dataframe(
        display,
        hide_index=True,
        height=400
    )

    st.download_button(
        "Export orders (CSV)",
        data=display.to_csv(index=False),
        file_name="paylens_transactions.csv",
        mime="text/csv"
    )

    st.divider()
    st.subheader("Payment Attempt History")

    if results.empty:
        st.info("No matching orders.")
        return

    order_id = st.number_input(
        "Enter an order ID from the table",
        min_value=1,
        value=int(results.iloc[0]["order_id"]),
        step=1
    )

    selected = results[
        results["order_id"] == order_id
    ]

    if selected.empty:
        st.warning("Order outside the current filter selection.")
        return

    history = payments[
        payments["order_id"] == order_id
    ].sort_values("attempt_number").copy()

    if history.empty:
        st.info("No payment attempt recorded.")
        return

    for column in ["attempted_at", "completed_at"]:
        history[column] = pd.to_datetime(
            history[column], utc=True,
            format="mixed"
        ).dt.tz_convert("Asia/Kolkata")

    st.dataframe(
        history,
        hide_index=True
    )
