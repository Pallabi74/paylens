import pandas as pd
import streamlit as st


def show_agent_performance(run_query):

    st.subheader("Assistant Performance")

    st.caption(
        "All recorded investigations, independent "
        "of the order filters."
    )

    metrics = run_query("""
        SELECT *
        FROM agent_mode_metrics
        ORDER BY assistant_mode
    """)

    if metrics.empty:
        st.info("No assistant interactions recorded.")
        return

    metrics = metrics.set_index("assistant_mode")

    definitions = [
        ("Requests", "requests", "{:,.0f}", False),
        ("Completed", "completed_requests", "{:,.0f}", False),
        ("Completion rate", "completion_rate_pct", "{:.2f}%", False),
        ("Rated requests", "rated_requests", "{:,.0f}", False),
        ("Feedback coverage", "feedback_coverage_pct", "{:.2f}%", False),
        ("Helpfulness", "helpfulness_pct", "{:.2f}%", False),
        ("Latency samples", "latency_samples", "{:,.0f}", False),
        ("Median latency", "p50_latency_ms", "{:,.2f} ms", False),
        ("P95 latency", "p95_latency_ms", "{:,.2f} ms", False),
        ("AI responses", "ai_responses", "{:,.0f}", True),
        ("Fallbacks", "fallbacks", "{:,.0f}", True),
        ("AI success rate", "ai_success_rate_pct", "{:.2f}%", True),
        ("Fallback rate", "fallback_rate_pct", "{:.2f}%", True)
    ]

    def format_metric(mode, field, fmt, local_only):

        if local_only and mode != "local_llm":
            return "N/A"

        if mode not in metrics.index:
            return "N/A"

        value = metrics.loc[mode, field]

        if pd.isna(value):
            return "N/A"

        return fmt.format(value)

    comparison = []

    for label, field, fmt, local_only in definitions:

        comparison.append({
            "Metric": label,
            "Rule-based": format_metric(
                "rule_based", field, fmt, local_only
            ),
            "Local AI": format_metric(
                "local_llm", field, fmt, local_only
            )
        })

    st.dataframe(
        pd.DataFrame(comparison),
        hide_index=True
    )

    st.caption(
        "Descriptive demo metrics. Small samples and "
        "voluntary feedback may not represent actual "
        "production performance."
    )

    with st.expander("Metric definitions"):

        st.markdown("""
        - **Completion:** Completed investigations / requests.
        - **Feedback coverage:** Rated / completed investigations.
        - **Helpfulness:** Helpful / rated investigations.
        - **P50 latency:** Median measured processing time.
        - **P95 latency:** 95th percentile processing time.
        - **AI success:** LLM responses / local AI requests.
        - **Fallback:** Fallback responses / local AI requests.
        """)

        st.caption(
            "Latency excludes database event logging. "
            "Measured fallback latency is included."
        )

    with st.expander("Investigation records"):

        records = run_query("""
            SELECT *
            FROM agent_request_metrics
            ORDER BY requested_at DESC
        """)

        st.dataframe(records, hide_index=True)

        st.download_button(
            "Export investigation records",
            data=records.to_csv(index=False),
            file_name="agent_investigations.csv",
            mime="text/csv"
        )
