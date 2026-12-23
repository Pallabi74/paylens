import time
from uuid import uuid4

import streamlit as st

from local_llm import explain_payment, MODEL_NAME
from payment_rules import diagnose_payment
from database_client import DatabaseError, execute_sql, public_demo
from agent_analytics import show_agent_performance
from benchmark_analytics import show_benchmark_analytics


def record_event(
    request_id,
    order_id,
    event_name,
    assistant_mode="rule_based",
    response_mode="",
    model_name="",
    latency_ms=None
):

    sql = """
        INSERT INTO agent_events (
            request_id,
            order_id,
            event_name,
            assistant_mode,
            response_mode,
            model_name,
            latency_ms
        )
        VALUES (
            :'request_id'::uuid,
            :'order_id'::bigint,
            :'event_name',
            :'assistant_mode',
            NULLIF(:'response_mode', ''),
            NULLIF(:'model_name', ''),
            NULLIF(:'latency_ms', '')::numeric
        )
        ON CONFLICT DO NOTHING;
    """

    latency = "" if latency_ms is None else str(latency_ms)

    execute_sql(
        sql,
        {
            "request_id": request_id,
            "order_id": int(order_id),
            "event_name": event_name,
            "assistant_mode": assistant_mode,
            "response_mode": response_mode,
            "model_name": model_name,
            "latency_ms": latency
        }
    )


def build_payment_facts(order, history):

    fields = [
        "attempt_number",
        "payment_method",
        "payment_status",
        "failure_reason"
    ]

    available = [
        field for field in fields
        if field in history.columns
    ]

    records = history[available].astype(object)
    records = records.where(records.notna(), None)

    return {
        "order_id": int(order["order_id"]),
        "order_status": order["order_status"],
        "order_amount": float(order["order_amount"]),
        "currency": "INR",
        "fulfillment_status": "NOT_AVAILABLE",
        "retry_eligibility": "NOT_AVAILABLE",
        "payment_attempts": len(history),
        "payment_history": records.to_dict("records")
    }


def show_interaction_analytics(run_query):

    st.divider()
    st.subheader("Assistant Interaction Analytics")

    events = run_query("""
        SELECT
            request_id,
            order_id,
            event_name,
            assistant_mode,
            response_mode,
            model_name,
            latency_ms,
            event_time
        FROM agent_events
        ORDER BY event_time DESC
    """)

    def count_requests(event):
        return events.loc[
            events["event_name"] == event,
            "request_id"
        ].nunique()

    requests = count_requests("diagnosis_requested")
    completed = count_requests("diagnosis_completed")
    helpful = count_requests("feedback_helpful")
    unhelpful = count_requests("feedback_not_helpful")

    rated = helpful + unhelpful

    completion_rate = (
        f"{100 * completed / requests:.2f}%"
        if requests else "N/A"
    )

    helpfulness = (
        f"{100 * helpful / rated:.2f}%"
        if rated else "N/A"
    )

    a, b, c, d = st.columns(4)

    a.metric("Requests", requests, border=True)
    b.metric("Completion Rate", completion_rate, border=True)
    c.metric("Rated Requests", rated, border=True)
    d.metric("Helpfulness", helpfulness, border=True)

    show_agent_performance(run_query)
    show_benchmark_analytics()

    with st.expander("Raw event log"):
        st.dataframe(events, hide_index=True)

    st.caption(
        "Metrics include recorded local demo interactions. "
        "Helpfulness does not establish verified issue resolution."
    )


def show_public_assistant(orders, payments):

    st.caption(
        "Public demo | Rule-based investigation. "
        "Local AI is available in the local installation."
    )

    if not orders.empty:

        order_id = st.number_input(
            "Enter order ID",
            min_value=1,
            value=int(orders.iloc[0]["order_id"]),
            step=1
        )

        selected = orders[orders["order_id"] == order_id]

        if selected.empty:
            st.warning("Order not found in the current selection.")

        elif st.button("Investigate Payment", type="primary"):

            order = selected.iloc[0]

            history = payments[
                payments["order_id"] == order_id
            ].sort_values("attempt_number")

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
            st.info(diagnose_payment(order, history))

    st.caption("Public demo interactions are not recorded.")

    st.divider()

    show_benchmark_analytics()


def show_assistant(orders, payments, run_query):

    if public_demo():
        show_public_assistant(orders, payments)
        return


    st.caption("Read-only payment investigation")

    if orders.empty:
        st.warning("No orders match the current filters.")
        show_interaction_analytics(run_query)
        return

    mode_label = st.radio(
        "Assistant Mode",
        ["Rule-based", "Local AI"],
        horizontal=True
    )

    mode = (
        "local_llm"
        if mode_label == "Local AI"
        else "rule_based"
    )

    if mode == "local_llm":
        st.warning("Experimental explanation mode. Verify against payment records and rule-based diagnosis.")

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

            st.session_state.pop("assistant_result", None)
            request_id = str(uuid4())

            try:

                record_event(
                    request_id, order_id,
                    "diagnosis_requested", mode
                )

                started = time.perf_counter()
                response = diagnose_payment(order, history)

                explanation = None
                response_mode = "rule_based"
                model_name = ""

                if mode == "local_llm":

                    model_name = MODEL_NAME

                    with st.spinner("Analyzing payment history..."):

                        try:

                            facts = build_payment_facts(
                                order, history
                            )

                            ai_result = explain_payment(
                                facts, response
                            )

                            explanation = ai_result["explanation"]
                            response_mode = "local_llm"

                        except RuntimeError:
                            response_mode = "rule_based_fallback"

                latency_ms = round(
                    (time.perf_counter() - started) * 1000,
                    2
                )

                record_event(
                    request_id,
                    order_id,
                    "diagnosis_completed",
                    mode,
                    response_mode,
                    model_name,
                    latency_ms
                )

                st.session_state["assistant_result"] = {
                    "request_id": request_id,
                    "order_id": int(order_id),
                    "requested_mode": mode,
                    "response_mode": response_mode,
                    "response": response,
                    "explanation": explanation,
                    "latency_ms": latency_ms,
                    "rated": False
                }

            except DatabaseError:
                st.error("Could not record the assistant event.")

        result = st.session_state.get("assistant_result")

        if (
            result
            and result["order_id"] == order_id
            and result.get("requested_mode") == mode
        ):

            st.subheader("Investigation Result")

            a, b, c, d = st.columns(4)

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

            d.metric(
                "Response Time",
                f'{result["latency_ms"] / 1000:.2f} s',
                border=True
            )

            st.dataframe(history, hide_index=True)

            st.markdown("**Rule-based diagnosis**")
            st.info(result["response"])

            if result["response_mode"] == "rule_based_fallback":
                st.warning(
                    "Local AI unavailable. "
                    "Rule-based diagnosis returned instead."
                )

            if result["explanation"]:
                st.markdown("**AI-generated explanation**")
                st.text(result["explanation"])
                st.caption(
                    "Model-generated interpretation. "
                    "Verify against payment records."
                )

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
                            event,
                            mode
                        )

                        result["rated"] = True
                        st.rerun()

                    except DatabaseError:
                        st.error("Feedback could not be saved.")

            else:
                st.success("Feedback recorded.")

    show_interaction_analytics(run_query)
