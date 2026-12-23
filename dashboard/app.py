

import subprocess
from io import StringIO

import pandas as pd
import streamlit as st
import altair as alt

st.set_page_config(
    page_title="PayLens",
    layout="wide"
)


def run_query(sql):
    result = subprocess.run(
        [
            "psql", "-d", "paylens_analytics",
            "-X", "--csv",
            "-v", "ON_ERROR_STOP=1",
            "-c", sql
        ],
        capture_output=True,
        text=True,
        check=True
    )

    return pd.read_csv(StringIO(result.stdout))


orders = run_query("""
    WITH payment_history AS (
        SELECT
            order_id,
            COUNT(*) AS attempts,
            MIN(attempt_number) FILTER (
                WHERE payment_status = 'FAILED'
            ) AS first_failure,
            MAX(attempt_number) FILTER (
                WHERE payment_status = 'SUCCESS'
            ) AS last_success
        FROM payment_attempts
        GROUP BY order_id
    )
    SELECT
        o.order_id,
        m.industry,
        o.order_amount,
        o.order_status,
        COALESCE(p.attempts, 0) AS attempts,
        CASE
            WHEN o.order_status = 'PAID'
                AND p.last_success > p.first_failure
            THEN 1
            ELSE 0
        END AS recovered
    FROM orders o
    JOIN merchants m
        ON o.merchant_id = m.merchant_id
    LEFT JOIN payment_history p
        ON o.order_id = p.order_id
""")

payments = run_query("""
    SELECT
        order_id,
        payment_method,
        payment_status,
        failure_reason
    FROM payment_attempts
""")

st.title("PayLens")
st.caption("Payment Recovery Intelligence | Synthetic Data")

industries = ["All"] + sorted(orders["industry"].unique().tolist())

industry = st.sidebar.selectbox(
    "Select industry",
    industries
)

if industry != "All":
    orders = orders[orders["industry"] == industry]

payments = payments[
    payments["order_id"].isin(orders["order_id"])
]

total_orders = len(orders)

paid_orders = (
    orders["order_status"] == "PAID"
).sum()

conversion = (
    paid_orders / total_orders * 100
    if total_orders else 0
)

recovered_orders = orders["recovered"].sum()

recovered_value = orders.loc[
    orders["recovered"] == 1,
    "order_amount"
].sum()


failed_orders = payments.loc[
    payments["payment_status"] == "FAILED",
    "order_id"
].nunique()

recovery_rate = (
    recovered_orders / failed_orders * 100
    if failed_orders else None
)

finalized_payments = payments[
    payments["payment_status"] != "PENDING"
]

payment_success_rate = (
    (finalized_payments["payment_status"] == "SUCCESS").mean() * 100
    if len(finalized_payments) else None
)

col1, col2, col3 = st.columns(3)

col1.metric(
    "Total Orders",
    f"{total_orders:,}",
    border=True
)

col2.metric(
    "Order Conversion",
    f"{conversion:.2f}%" if total_orders else "N/A",
    border=True,
    help="Paid orders divided by total created orders."
)

col3.metric(
    "Payment Success",
    f"{payment_success_rate:.2f}%"
    if payment_success_rate is not None else "N/A",
    border=True,
    help="Successful attempts divided by finalized attempts."
)

col4, col5, col6 = st.columns(3)

col4.metric(
    "Recovered Orders",
    f"{recovered_orders:,}",
    border=True
)

col5.metric(
    "Recovery Rate",
    f"{recovery_rate:.2f}%"
    if recovery_rate is not None else "N/A",
    border=True,
    help="Recovered orders divided by orders with previous failures."
)

col6.metric(
    "Recovered Order Value",
    f"₹{recovered_value / 10000000:.2f} Cr"
    if recovered_value >= 10000000
    else f"₹{recovered_value:,.0f}",
    border=True,
    help=f"Exact simulated recovered value: ₹{recovered_value:,.2f}"
)

st.divider()

st.subheader("Order Conversion Funnel")

funnel = pd.Series({
    "Created": total_orders,
    "Attempted": (orders["attempts"] > 0).sum(),
    "Paid": paid_orders
})

funnel_df = funnel.rename_axis("Stage").reset_index(
    name="Orders"
)

chart = alt.Chart(funnel_df).mark_bar().encode(
    x=alt.X("Orders:Q", title="Number of orders"),
    y=alt.Y(
        "Stage:N",
        sort=["Created", "Attempted", "Paid"],
        title=None
    ),
    tooltip=["Stage", "Orders"]
).properties(height=180)

st.altair_chart(chart)
left, right = st.columns(2)

with left:

    st.subheader("Payment Method Success Rate (%)")

    finalized = payments[
        payments["payment_status"] != "PENDING"
    ].copy()

    finalized["success"] = (
        finalized["payment_status"] == "SUCCESS"
    )

    success_rate = (
        finalized.groupby("payment_method")["success"].mean() * 100
    )

    st.bar_chart(success_rate)

with right:

    st.subheader("Payment Failure Reasons")

    failures = payments[
        payments["payment_status"] == "FAILED"
    ]

    reasons = failures["failure_reason"].value_counts()

    reason_df = reasons.rename_axis("Reason").reset_index(
        name="Failures"
    )

    chart = alt.Chart(reason_df).mark_bar().encode(
        x=alt.X("Failures:Q"),
        y=alt.Y("Reason:N", sort="-x", title=None),
        tooltip=["Reason", "Failures"]
    ).properties(height=300)

    st.altair_chart(chart)
