import streamlit as st
import subprocess
from uuid import uuid4


def record_event(request_id, order_id, event_name):

    sql = """
        INSERT INTO agent_events (
            request_id, order_id, event_name
        )
        VALUES (
            :'request_id'::uuid,
            :'order_id'::bigint,
            :'event_name'
        )
        ON CONFLICT DO NOTHING;
    """

    subprocess.run(
        [
            "psql", "-X",
            "-d", "paylens_analytics",
            "-v", "ON_ERROR_STOP=1",
            "-v", f"request_id={request_id}",
            "-v", f"order_id={int(order_id)}",
            "-v", f"event_name={event_name}"
        ],
        input=sql,
        text=True,
        capture_output=True,
        check=True
    )


def diagnose_payment(order, history):

    if history.empty:
        return "No payment attempt recorded. Investigate checkout initiation."

    if history["payment_status"].eq("PENDING").any():
        return "Payment is pending. Verify the final status before considering another attempt."

    if order["order_status"] == "PAID":
        return "Order is recorded as paid. Verify fulfillment status and do not initiate another payment."

    if history["payment_status"].eq("FAILED").any():
        return "Review the recorded failure reasons, final order status and eligibility for further action."

    return "Payment was not completed. Investigate the recorded customer journey."


def show_assistant(orders, payments, run_query):

    st.caption("Read-only payment investigation | Rule-based prototype")

    order_id = st.number_input(
        "Enter order ID",
        min_value=1,
        value=int(orders.iloc[0]["order_id"]),
        step=1
    )

    selected = orders[orders["order_id"] == order_id]

    if selected.empty:

        st.warning("Order not found in the current selection.")

    else:

        order = selected.iloc[0]

        history = payments[
            payments["order_id"] == order_id
        ].sort_values("attempt_number")

        if st.button("Investigate Payment", type="primary"):

            request_id = str(uuid4())

            try:

                record_event(
                    request_id, order_id, "diagnosis_requested"
                )

                response = diagnose_payment(order, history)

                record_event(
                    request_id, order_id, "diagnosis_completed"
                )

                st.session_state["assistant_result"] = {
                    "request_id": request_id,
                    "order_id": int(order_id),
                    "response": response,
                    "rated": False
                }

            except subprocess.CalledProcessError as error:

                st.error("Could not record the assistant event.")
                st.code(error.stderr)

        result = st.session_state.get("assistant_result")

        if result and result["order_id"] == order_id:

            st.subheader("Investigation Result")

            a, b, c = st.columns(3)

            a.metric(
                "Order Status",
                order["order_status"],
                border=True
            )

            b.metric(
                "Order Value",
                f'₹{order["order_amount"]:,.0f}',
                border=True
            )

            c.metric(
                "Payment Attempts",
                len(history),
                border=True
            )

            st.dataframe(history, hide_index=True)

            st.info(result["response"])

            if not result["rated"]:

                st.write("Was this investigation helpful?")

                left, right = st.columns(2)

                helpful = left.button("Helpful")
                unhelpful = right.button("Not Helpful")

                if helpful or unhelpful:

                    event = (
                        "feedback_helpful"
                        if helpful
                        else "feedback_not_helpful"
                    )

                    try:

                        record_event(
                            result["request_id"],
                            order_id,
                            event
                        )

                        result["rated"] = True
                        st.rerun()

                    except subprocess.CalledProcessError:

                        st.error("Feedback could not be saved.")

            else:

                st.success("Feedback recorded.")

    st.divider()

    st.subheader("Assistant Interaction Analytics")

    events = run_query("""
        SELECT
            request_id,
            order_id,
            event_name,
            event_time
        FROM agent_events
        ORDER BY event_time DESC
    """)

    requests = events.loc[
        events["event_name"] == "diagnosis_requested",
        "request_id"
    ].nunique()

    completed = events.loc[
        events["event_name"] == "diagnosis_completed",
        "request_id"
    ].nunique()

    helpful_count = events.loc[
        events["event_name"] == "feedback_helpful",
        "request_id"
    ].nunique()

    unhelpful_count = events.loc[
        events["event_name"] == "feedback_not_helpful",
        "request_id"
    ].nunique()

    rated = helpful_count + unhelpful_count

    completion_rate = (
        completed / requests * 100
        if requests else None
    )

    helpfulness = (
        helpful_count / rated * 100
        if rated else None
    )

    a, b, c, d = st.columns(4)

    a.metric("Requests", requests, border=True)

    b.metric(
        "Completion Rate",
        f"{completion_rate:.2f}%"
        if completion_rate is not None else "N/A",
        border=True
    )

    c.metric("Rated Requests", rated, border=True)

    d.metric(
        "Helpfulness",
        f"{helpfulness:.2f}%"
        if helpfulness is not None else "N/A",
        border=True
    )

    st.dataframe(events, hide_index=True)

    st.caption(
        "Metrics include recorded local demo interactions. "
        "Helpfulness does not establish verified issue resolution."
    )
