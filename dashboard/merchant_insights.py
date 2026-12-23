import pandas as pd
import streamlit as st
import altair as alt


def show_merchants(
    orders, all_orders, registry,
    industry, merchant, end_date
):

    registry["registered_date"] = pd.to_datetime(
        registry["registered_date"]
    ).dt.date

    if industry != "All":
        registry = registry[
            registry["industry"] == industry
        ]

    if merchant is not None:
        registry = registry[
            registry["merchant_id"] == merchant
        ]

    eligible = registry[
        registry["registered_date"] <= end_date
    ]

    data = orders.copy()

    data["paid"] = data["order_status"].eq("PAID")

    data["paid_value"] = data["order_amount"].where(
        data["paid"], 0
    )

    stats = data.groupby(
        "merchant_id", as_index=False
    ).agg(
        total_orders=("order_id", "count"),
        paid_orders=("paid", "sum"),
        paid_value=("paid_value", "sum")
    )

    performance = eligible.merge(
        stats, on="merchant_id", how="left"
    )

    columns = [
        "total_orders", "paid_orders", "paid_value"
    ]

    performance[columns] = performance[
        columns
    ].fillna(0)

    total_merchants = len(performance)

    active_merchants = int(
        performance["total_orders"].gt(0).sum()
    )

    inactive_merchants = total_merchants - active_merchants

    activity_rate = (
        active_merchants / total_merchants * 100
        if total_merchants else None
    )

    a, b, c, d = st.columns(4)

    a.metric(
        "Registered Merchants",
        total_merchants,
        border=True
    )

    b.metric(
        "Active Merchants",
        active_merchants,
        border=True
    )

    c.metric(
        "Merchants Without Orders",
        inactive_merchants,
        border=True
    )

    d.metric(
        "Activity Rate",
        f"{activity_rate:.2f}%"
        if activity_rate is not None else "N/A",
        border=True
    )

    st.subheader("Merchant Segmentation")

    performance["segment"] = pd.cut(
        performance["total_orders"],
        bins=[-1, 0, 20, 75, float("inf")],
        labels=[
            "No orders",
            "Low volume",
            "Medium volume",
            "High volume"
        ]
    )

    segments = performance.groupby(
        "segment", observed=True
    ).agg(
        merchants=("merchant_id", "count"),
        orders=("total_orders", "sum"),
        paid_value=("paid_value", "sum")
    )

    st.bar_chart(segments["merchants"])

    st.dataframe(
        segments.reset_index(),
        hide_index=True
    )

    st.caption(
        "Volume segments are defined for the selected period: "
        "Low = 1–20, Medium = 21–75, High = 76+ orders."
    )

    st.subheader("Merchant Performance")

    performance["conversion_rate"] = (
        100 * performance["paid_orders"]
        / performance["total_orders"].replace(
            0, float("nan")
        )
    )

    st.dataframe(
        performance.sort_values(
            "total_orders", ascending=False
        ).round(2),
        hide_index=True
    )

    st.download_button(
        "Export merchant report",
        performance.to_csv(index=False),
        file_name="paylens_merchants.csv",
        mime="text/csv"
    )

    st.divider()

    st.subheader("Monthly Merchant Cohorts")

    registry = registry.copy()

    registry["cohort"] = pd.to_datetime(
        registry["registered_date"]
    ).dt.to_period("M")

    activity = all_orders.merge(
        registry[["merchant_id", "cohort"]],
        on="merchant_id"
    )

    activity["activity_month"] = pd.to_datetime(
        activity["order_date"]
    ).dt.to_period("M")

    counts = activity.groupby([
        "cohort", "activity_month"
    ])["merchant_id"].nunique()

    last_month = pd.Period(
        all_orders["order_date"].max(),
        freq="M"
    )

    cohort_rows = []

    for cohort, size in registry.groupby(
        "cohort"
    )["merchant_id"].nunique().items():

        months = (last_month - cohort).n + 1

        for month in range(max(0, months)):

            active = counts.get(
                (cohort, cohort + month), 0
            )

            cohort_rows.append({
                "Cohort": str(cohort),
                "Month": month,
                "Merchants": size,
                "Active": active,
                "ActivityRate": 100 * active / size
            })

    cohorts = pd.DataFrame(cohort_rows)

    if not cohorts.empty:

        chart = alt.Chart(cohorts).mark_rect().encode(
            x=alt.X("Month:O", title="Months since registration"),
            y=alt.Y("Cohort:N", title="Registration month"),
            color=alt.Color(
                "ActivityRate:Q",
                scale=alt.Scale(
                    domain=[0, 100],
                    scheme="teals"
                )
            ),
            tooltip=[
                "Cohort",
                "Month",
                "Merchants",
                "Active",
                alt.Tooltip(
                    "ActivityRate:Q",
                    format=".2f"
                )
            ]
        ).properties(height=250)

        st.altair_chart(chart)

        st.dataframe(
            cohorts.round(2),
            hide_index=True
        )

    st.caption(
        "Cohorts use the full observed order history for "
        "selected merchants, independently of the date filter. "
        "Order activity is a business engagement proxy, "
        "not measured application retention."
    )
