


import pandas as pd
import streamlit as st
from transactions import show_transactions
from trends import show_trends
from business_insights import show_business_insights
from recovery import show_recovery
from merchant_insights import show_merchants
from experiments import show_experiments
from assistant import show_assistant
from data_quality import show_data_quality
from database_client import DatabaseError, query_dataframe
from snapshot_cache import load_snapshot, clear_snapshot
import altair as alt

st.set_page_config(
    page_title="PayLens",
    layout="wide"
)


def run_query(sql):

    try:
        return query_dataframe(sql)

    except DatabaseError as error:
        st.error(str(error))
        st.stop()


st.sidebar.title("PayLens")

page = st.sidebar.radio(
    "Workspace",
    ["Overview", "Transactions", "Recovery Analytics", "Merchant Insights", "Experiments", "Assistant Lab", "Data Quality"]
)


page_titles = {
    "Overview": "Payment Operations Overview",
    "Transactions": "Transaction Investigation",
    "Recovery Analytics": "Recovery Analytics",
    "Merchant Insights": "Merchant Insights",
    "Experiments": "Experimentation Workspace",
    "Assistant Lab": "Payment Troubleshooting Assistant",
    "Data Quality": "Data Quality"
}

st.title(page_titles[page])


st.caption("PayLens | Synthetic payment data")

if page == "Experiments":

    merchant_count = run_query(
        "SELECT COUNT(*) AS total FROM merchants"
    )

    show_experiments(
        int(merchant_count.iloc[0]["total"])
    )

    st.stop()

if page == "Data Quality":
    show_data_quality(run_query)
    st.stop()

analytics_pages = {
    "Overview",
    "Recovery Analytics",
    "Merchant Insights"
}

refresh_requested = False

if page in analytics_pages:
    refresh_requested = st.sidebar.button("Refresh data")

    if refresh_requested:
        clear_snapshot()

    st.sidebar.caption(
        "Analytics snapshot refreshes on demand "
        "or after 60 seconds on the next interaction."
    )


def read_snapshot(sql):
    if page not in analytics_pages:
        return run_query(sql)

    try:
        return load_snapshot(sql)
    except DatabaseError as error:
        st.error(str(error))
        st.stop()


orders = read_snapshot("""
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
        m.merchant_id,
        m.merchant_name,
        m.industry,
        (o.created_at AT TIME ZONE 'Asia/Kolkata')::date AS order_date,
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


payments = read_snapshot("""
    SELECT
        order_id,
        attempt_number,
        payment_method,
        payment_status,
        failure_reason,
        attempted_at,
        completed_at
    FROM payment_attempts
""")





if refresh_requested:
    st.sidebar.success("Order and payment data refreshed.")

orders["order_date"] = pd.to_datetime(
    orders["order_date"]
).dt.date


min_date = orders["order_date"].min()
max_date = orders["order_date"].max()

all_orders = orders.copy()

st.sidebar.header("Filters")

industries = ["All"] + sorted(
    orders["industry"].unique().tolist()
)

industry = st.sidebar.selectbox(
    "Industry", industries
)

if industry != "All":
    orders = orders[
        orders["industry"] == industry
    ]

merchant_names = (
    orders[["merchant_id", "merchant_name"]]
    .drop_duplicates()
    .set_index("merchant_id")["merchant_name"]
    .to_dict()
)

merchant_options = [None] + sorted(merchant_names)

merchant = st.sidebar.selectbox(
    "Merchant",
    merchant_options,
    format_func=lambda mid:
        "All merchants" if mid is None
        else merchant_names[mid]
)

if merchant is not None:
    orders = orders[
        orders["merchant_id"] == merchant
    ]

date_range = st.sidebar.date_input(
    "Order creation date",
    value=(min_date, max_date),
    min_value=min_date,
    max_value=max_date
)

if len(date_range) != 2:
    st.info("Please select both dates.")
    st.stop()

start_date, end_date = date_range

orders = orders[
    (orders["order_date"] >= start_date)
    & (orders["order_date"] <= end_date)
]

payments = payments[
    payments["order_id"].isin(orders["order_id"])
]

st.sidebar.caption(
    "Order analytics use the selected cohort. Monitoring and validation have separate scopes."
)

st.caption(
    f"Selected period: {start_date} to {end_date}"
)

if orders.empty and page != "Merchant Insights":
    st.info("No orders found for this selection.")
    st.stop()


if page == "Transactions":
    show_transactions(orders, payments)
    st.stop()


if page == "Recovery Analytics":
    show_recovery(orders, payments)
    st.stop()


if page == "Merchant Insights":

    registry = read_snapshot("""
        SELECT
            merchant_id,
            merchant_name,
            industry,
            (registered_at AT TIME ZONE 'Asia/Kolkata')::date
                AS registered_date
        FROM merchants
    """)

    show_merchants(
        orders, all_orders, registry,
        industry, merchant, end_date
    )

    st.stop()




if page == "Assistant Lab":
    show_assistant(orders, payments, run_query)
    st.stop()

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

show_business_insights(orders, payments)

st.divider()

show_trends(orders)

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


    method_df = success_rate.rename_axis(
        "Method"
    ).reset_index(name="SuccessRate")

    chart = alt.Chart(method_df).mark_bar().encode(
        x=alt.X(
            "SuccessRate:Q",
            title="Success rate (%)",
            scale=alt.Scale(domain=[0, 100])
        ),
        y=alt.Y("Method:N", sort="-x", title=None),
        tooltip=[
            "Method",
            alt.Tooltip("SuccessRate:Q", format=".2f")
        ]
    ).properties(height=250)

    st.altair_chart(chart)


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
