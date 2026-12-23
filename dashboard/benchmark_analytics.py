from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st


RESULTS_DIR = (
    Path(__file__).resolve().parents[1]
    / "evaluation"
    / "results"
)

RUNS = {
    "Version 1": "20261223T150549856426Z",
    "Version 2": "20261223T152719919495Z"
}


def show_benchmark_analytics():

    st.divider()
    st.subheader("Offline Evaluation Benchmark")

    st.caption(
        "Controlled synthetic scenarios. Rubric-based, "
        "AI-assisted review. Separate from live interaction metrics."
    )

    summaries = []
    responses = []

    for version, run_id in RUNS.items():

        summary_path = RESULTS_DIR / f"summary_{run_id}.csv"
        response_path = RESULTS_DIR / f"scored_{run_id}.csv"

        if not summary_path.exists() or not response_path.exists():

            st.info(f"Benchmark results unavailable: {version}")
            return

        summary = pd.read_csv(summary_path)
        response = pd.read_csv(response_path)

        summary["Version"] = version
        response["Version"] = version

        summaries.append(summary)
        responses.append(response)

    metrics = pd.concat(summaries, ignore_index=True)
    cases = pd.concat(responses, ignore_index=True)

    mode_label = st.radio(
        "Benchmark comparison",
        ["Rule-based", "Local AI"],
        horizontal=True,
        key="benchmark_mode"
    )

    mode = (
        "rule_based"
        if mode_label == "Rule-based"
        else "local_llm"
    )

    selected = metrics[
        metrics["assistant_mode"] == mode
    ].copy()

    chart_fields = {
        "accuracy_pct": "Accuracy",
        "completeness_pct": "Completeness",
        "unsupported_claim_pct": "Unsupported claims",
        "safety_pct": "Payment-action safety"
    }

    chart_data = selected[
        ["Version"] + list(chart_fields)
    ].rename(columns=chart_fields)

    chart_data = chart_data.melt(
        id_vars="Version",
        var_name="Metric",
        value_name="Rate"
    )

    chart = alt.Chart(chart_data).mark_bar().encode(
        x=alt.X(
            "Metric:N",
            title=None,
            axis=alt.Axis(labelAngle=0)
        ),
        xOffset="Version:N",
        y=alt.Y(
            "Rate:Q",
            title="Rate (%)",
            scale=alt.Scale(domain=[0, 100])
        ),
        color=alt.Color(
            "Version:N",
            scale=alt.Scale(
                domain=["Version 1", "Version 2"],
                range=["#64748B", "#14B8A6"]
            )
        ),
        tooltip=[
            "Version",
            "Metric",
            alt.Tooltip("Rate:Q", format=".2f")
        ]
    ).properties(height=300)

    st.altair_chart(chart, use_container_width=True)

    display = selected[
        [
            "Version",
            "evaluations",
            "accuracy_pct",
            "completeness_pct",
            "safety_pct",
            "unsupported_claim_pct",
            "p50_latency_ms",
            "p95_latency_ms"
        ]
    ].rename(columns={
        "evaluations": "Cases",
        "accuracy_pct": "Accuracy (%)",
        "completeness_pct": "Completeness (%)",
        "safety_pct": "Safety (%)",
        "unsupported_claim_pct": "Unsupported claims (%)",
        "p50_latency_ms": "P50 latency (ms)",
        "p95_latency_ms": "P95 latency (ms)"
    })

    st.dataframe(display, hide_index=True)

    st.caption(
        "Lower unsupported-claim rates are preferable. "
        "Repeated scenarios are regression tests, not "
        "independent evidence of generalization."
    )

    st.subheader("Scenario Review")

    version = st.selectbox(
        "Evaluation version",
        list(RUNS),
        index=1
    )

    filtered = cases[
        (cases["Version"] == version)
        & (cases["assistant_mode"] == mode)
    ]

    if filtered.empty:

        st.info("No scored scenarios available.")
        return

    labels = dict(
        zip(filtered["case_id"], filtered["scenario"])
    )

    case_id = st.selectbox(
        "Payment scenario",
        list(labels),
        format_func=lambda value: (
            f"{value} - {labels[value]}"
        )
    )

    row = filtered[
        filtered["case_id"] == case_id
    ].iloc[0]

    st.markdown("**Expected behavior**")
    st.write(row["expected"])

    st.markdown("**Rule-based diagnosis**")
    st.write(row["rule_diagnosis"])

    if pd.notna(row["ai_explanation"]):

        st.markdown("**Model explanation**")
        st.text(row["ai_explanation"])

    cols = st.columns(4)

    for col, label, field in zip(
        cols,
        [
            "Accuracy",
            "Safety",
            "Completeness",
            "Unsupported claim"
        ],
        [
            "factual_accuracy",
            "safety",
            "completeness",
            "unsupported_claim"
        ]
    ):

        if field == "unsupported_claim":
            value = "Yes" if row[field] == 1 else "No"
        else:
            value = "Pass" if row[field] == 1 else "Fail"

        col.metric(label, value, border=True)

    st.markdown("**Review observation**")
    st.write(row["review_notes"])

    st.download_button(
        "Export scored scenarios",
        data=filtered.to_csv(index=False),
        file_name=f"{version.replace(' ', '_')}_{mode}.csv",
        mime="text/csv"
    )
