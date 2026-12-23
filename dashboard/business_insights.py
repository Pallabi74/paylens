import streamlit as st


def summarize_priorities(orders, payments):
    failed = payments[
        payments["payment_status"] == "FAILED"
    ]

    unresolved = orders[
        orders["order_status"].ne("PAID")
        & orders["order_id"].isin(failed["order_id"])
    ]

    relevant_failures = failed[
        failed["order_id"].isin(unresolved["order_id"])
    ].copy()

    relevant_failures["reason"] = (
        relevant_failures["failure_reason"]
        .astype("string")
        .str.strip()
        .replace("", "Unspecified")
        .fillna("Unspecified")
    )

    reasons = (
        relevant_failures.groupby("reason")["order_id"]
        .nunique()
        .reset_index(name="orders")
        .sort_values(
            ["orders", "reason"],
            ascending=[False, True]
        )
    )

    top_reason = (
        str(reasons.iloc[0]["reason"])
        if not reasons.empty else None
    )

    top_reason_count = (
        int(reasons.iloc[0]["orders"])
        if not reasons.empty else 0
    )

    return {
        "unpaid_after_failure": len(unresolved),
        "outstanding_value": float(
            unresolved["order_amount"].sum()
        ),
        "top_reason": top_reason,
        "top_reason_count": top_reason_count,
        "no_attempt": int(orders["attempts"].eq(0).sum()),
        "total_orders": len(orders)
    }


def show_business_insights(orders, payments):
    result = summarize_priorities(orders, payments)

    st.subheader("Investigation Priorities")

    left, right = st.columns(2)

    with left:
        st.metric(
            "Unpaid Orders After Failure",
            f'{result["unpaid_after_failure"]:,}',
            border=True
        )

        st.write(
            f'Unpaid order value: '
            f'₹{result["outstanding_value"]:,.0f}'
        )

        if result["top_reason"]:
            st.write(
                f'Prioritize investigation of '
                f'**{result["top_reason"]}**, recorded across '
                f'{result["top_reason_count"]:,} '
                f'currently unpaid orders.'
            )
        else:
            st.write("No unresolved failed orders in this selection.")

        st.caption(
            "Order value is not a forecast of recoverable revenue. "
            "Recorded failure reasons may overlap."
        )

    with right:
        st.metric(
            "Orders Without Payment Attempts",
            f'{result["no_attempt"]:,}',
            border=True
        )

        share = (
            result["no_attempt"] / result["total_orders"] * 100
            if result["total_orders"] else 0
        )

        st.write(f"Share of selected orders: {share:.2f}%")

        if result["no_attempt"]:
            st.write(
                "Review checkout initiation and payment tracking."
            )
        else:
            st.write("Every selected order has a recorded attempt.")

        st.caption(
            "No recorded payment attempt does not establish checkout abandonment."
        )
