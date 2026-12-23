import streamlit as st


def show_data_quality(run_query):

    st.caption(
        "Database-wide validation of payment records "
        "and assistant events."
    )

    checks = run_query("""
        SELECT
            check_name,
            scope,
            severity,
            records_checked,
            violations,
            violation_rate_pct,
            status
        FROM data_quality_checks
        ORDER BY
            violations DESC,
            CASE
                WHEN severity = 'Critical' THEN 1
                ELSE 2
            END,
            check_name
    """)

    passed = int(checks["status"].eq("PASS").sum())
    failed = int(checks["status"].eq("FAIL").sum())
    skipped = int(checks["status"].eq("NOT_APPLICABLE").sum())

    critical_failed = int(
        (
            checks["severity"].eq("Critical")
            & checks["status"].eq("FAIL")
        ).sum()
    )

    evaluated = passed + failed

    pass_rate = (
        f"{100 * passed / evaluated:.2f}%"
        if evaluated else "N/A"
    )

    a, b, c, d = st.columns(4)

    a.metric("Validation Checks", len(checks), border=True)
    b.metric("Pass Rate", pass_rate, border=True)
    c.metric("Failed Checks", failed, border=True)
    d.metric("Critical Failed Checks", critical_failed, border=True)

    if critical_failed:
        st.error(
            "Critical data quality issues detected. "
            "Investigate before using affected metrics."
        )
    elif failed:
        st.warning(
            "Data quality issues require investigation."
        )
    elif skipped:
        st.info(
            f"{passed} checks passed. "
            f"{skipped} checks had no eligible records."
        )
    elif evaluated:
        st.success("All implemented data quality checks passed.")
    else:
        st.info("No checks could be evaluated.")

    st.divider()

    st.subheader("Validation Results")

    left, right = st.columns(2)

    severity = left.selectbox(
        "Severity",
        ["All", "Critical", "High"]
    )

    status = right.selectbox(
        "Check result",
        ["All", "PASS", "FAIL", "NOT_APPLICABLE"]
    )

    filtered = checks.copy()

    if severity != "All":
        filtered = filtered[
            filtered["severity"] == severity
        ]

    if status != "All":
        filtered = filtered[
            filtered["status"] == status
        ]

    st.caption(f"{len(filtered)} matching checks")

    display = filtered.rename(columns={
        "check_name": "Validation Check",
        "scope": "Scope",
        "severity": "Severity",
        "records_checked": "Records Checked",
        "violations": "Violations",
        "violation_rate_pct": "Violation Rate (%)",
        "status": "Result"
    })

    st.dataframe(
        display,
        hide_index=True
    )

    st.download_button(
        "Export validation report (CSV)",
        data=checks.to_csv(index=False),
        file_name="paylens_data_quality_report.csv",
        mime="text/csv"
    )

    with st.expander("Validation methodology"):

        st.markdown("""
- **Critical:** Referential integrity, valid order amounts
  and payment-order consistency.
- **High:** Event sequencing, timestamp consistency
  and assistant event integrity.
- **Pass rate:** Passed checks divided by evaluated checks.
- **Not applicable:** No eligible records were available.
        """)

        st.caption(
            "Passing these checks does not establish "
            "complete data accuracy or production readiness."
        )
