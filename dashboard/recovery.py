import pandas as pd
import streamlit as st
import altair as alt


def show_recovery(orders, payments):

    failed = payments[
        payments["payment_status"] == "FAILED"
    ].sort_values("attempt_number")

    first_failure = failed.drop_duplicates(
        "order_id"
    )[[
        "order_id",
        "attempt_number",
        "payment_method",
        "completed_at"
    ]].rename(columns={
        "attempt_number": "failed_attempt",
        "payment_method": "failed_method",
        "completed_at": "failed_at"
    })

    successful = payments[
        payments["payment_status"] == "SUCCESS"
    ][[
        "order_id",
        "attempt_number",
        "payment_method",
        "completed_at"
    ]].rename(columns={
        "attempt_number": "success_attempt",
        "payment_method": "success_method",
        "completed_at": "success_at"
    })

    recovered = first_failure.merge(
        successful, on="order_id"
    )

    recovered = recovered[
        recovered["success_attempt"]
        > recovered["failed_attempt"]
    ].sort_values("success_attempt")

    recovered = recovered.drop_duplicates("order_id")

    recovered = recovered.merge(
        orders[[
            "order_id",
            "industry",
            "order_amount",
            "order_status"
        ]],
        on="order_id"
    )

    recovered = recovered[
        recovered["order_status"] == "PAID"
    ].copy()

    failed_count = first_failure["order_id"].nunique()
    recovered_count = len(recovered)

    recovery_rate = (
        recovered_count / failed_count * 100
        if failed_count else None
    )

    recovered_value = recovered["order_amount"].sum()

    col1, col2, col3, col4 = st.columns(4)

    col1.metric(
        "Orders With Failures",
        f"{failed_count:,}",
        border=True
    )

    col2.metric(
        "Recovered Orders",
        f"{recovered_count:,}",
        border=True
    )

    col3.metric(
        "Recovery Rate",
        f"{recovery_rate:.2f}%"
        if recovery_rate is not None else "N/A",
        border=True
    )

    col4.metric(
        "Recovered Value",
        f"₹{recovered_value / 10000000:.2f} Cr"
        if recovered_value >= 10000000
        else f"₹{recovered_value:,.0f}",
        border=True
    )

    st.divider()

    st.subheader("Recovery Outcome")

    outcomes = pd.DataFrame({
        "Outcome": ["Recovered", "Not Recovered"],
        "Orders": [
            recovered_count,
            failed_count - recovered_count
        ]
    })

    st.bar_chart(
        outcomes.set_index("Outcome")
    )

    st.subheader("Recovery Time Analysis")

    recovered["failed_at"] = pd.to_datetime(
        recovered["failed_at"],
        utc=True, format="mixed",
        errors="coerce"
    )

    recovered["success_at"] = pd.to_datetime(
        recovered["success_at"],
        utc=True, format="mixed",
        errors="coerce"
    )

    recovered["recovery_minutes"] = (
        recovered["success_at"]
        - recovered["failed_at"]
    ).dt.total_seconds() / 60

    valid = recovered[
        recovered["recovery_minutes"] >= 0
    ]

    median_time = valid["recovery_minutes"].median()

    st.metric(
        "Median Recovery Time",
        f"{median_time:.2f} minutes"
        if pd.notna(median_time) else "N/A",
        border=True
    )

    if not valid.empty:

        chart = alt.Chart(valid[[
            "recovery_minutes"
        ]]).mark_bar().encode(
            x=alt.X(
                "recovery_minutes:Q",
                bin=alt.Bin(maxbins=20),
                title="Recovery time (minutes)"
            ),
            y=alt.Y("count():Q", title="Orders")
        ).properties(height=250)

        st.altair_chart(chart)

    st.subheader("Industry-wise Recovery")

    affected = orders[
        orders["order_id"].isin(first_failure["order_id"])
    ].copy()

    affected["was_recovered"] = affected[
        "order_id"
    ].isin(recovered["order_id"])

    segments = affected.groupby(
        "industry", as_index=False
    ).agg(
        failed_orders=("order_id", "count"),
        recovered_orders=("was_recovered", "sum")
    )

    segments["recovery_rate"] = (
        100 * segments["recovered_orders"]
        / segments["failed_orders"]
    )

    st.dataframe(
        segments.round(2),
        hide_index=True
    )

    st.subheader("Successful Retry Journeys")

    journeys = recovered.groupby([
        "failed_method", "success_method"
    ]).size().reset_index(name="recovered_orders")

    st.dataframe(
        journeys.sort_values(
            "recovered_orders", ascending=False
        ),
        hide_index=True
    )

    st.download_button(
        "Export recovery report",
        recovered.to_csv(index=False),
        file_name="paylens_recovery_report.csv",
        mime="text/csv"
    )

    st.caption(
        "Observed recovery in synthetic data. "
        "These results do not establish causal impact of retries or AI."
    )

