import pandas as pd
import streamlit as st
import altair as alt


def show_trends(orders):

    st.subheader("Performance Trends")

    frequency = st.selectbox(
        "Time granularity",
        ["Daily", "Weekly", "Monthly"],
        index=1
    )

    frequency_map = {
        "Daily": "D",
        "Weekly": "W-SUN",
        "Monthly": "M"
    }

    data = orders.copy()

    data["period"] = pd.to_datetime(
        data["order_date"]
    ).dt.to_period(
        frequency_map[frequency]
    ).dt.start_time

    data["paid"] = data["order_status"].eq("PAID")

    trends = data.groupby(
        "period", as_index=False
    ).agg(
        total_orders=("order_id", "count"),
        paid_orders=("paid", "sum")
    )

    trends["conversion_rate"] = (
        trends["paid_orders"]
        / trends["total_orders"] * 100
    )

    left, right = st.columns(2)

    with left:

        st.markdown("**Order Volume**")

        chart = alt.Chart(trends).mark_line(
            point=True
        ).encode(
            x=alt.X("period:T", title=None),
            y=alt.Y("total_orders:Q", title="Orders"),
            tooltip=["period:T", "total_orders:Q"]
        ).properties(height=250)

        st.altair_chart(chart)

    with right:

        st.markdown("**Order Conversion Rate**")

        chart = alt.Chart(trends).mark_line(
            point=True
        ).encode(
            x=alt.X("period:T", title=None),
            y=alt.Y(
                "conversion_rate:Q",
                title="Conversion (%)",
                scale=alt.Scale(domain=[0, 100])
            ),
            tooltip=[
                "period:T",
                "total_orders:Q",
                "paid_orders:Q",
                alt.Tooltip(
                    "conversion_rate:Q",
                    format=".2f"
                )
            ]
        ).properties(height=250)

        st.altair_chart(chart)

    st.caption(
        "Based on order creation cohorts and recorded outcomes. "
        "First and last periods may be incomplete."
    )
