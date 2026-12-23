import streamlit as st

from math import sqrt, ceil, erfc
from statistics import NormalDist


def show_experiments(total_merchants):

    st.subheader("Experiment Design")

    st.write(
        "Test whether guided payment troubleshooting "
        "improves verified merchant issue resolution."
    )

    st.caption(
        "Randomization unit: merchant. "
        "Primary metric: verified resolution within "
        "a pre-defined observation window."
    )

    st.subheader("Sample Size Calculator")

    c1, c2 = st.columns(2)

    baseline = c1.number_input(
        "Assumed baseline resolution rate (%)",
        1.0, 98.0, 40.0
    ) / 100

    uplift = c2.number_input(
        "Minimum detectable uplift (percentage points)",
        0.5, 40.0, 8.0
    ) / 100

    c3, c4 = st.columns(2)

    alpha = c3.selectbox(
        "Significance level",
        [0.05, 0.01]
    )

    power = c4.selectbox(
        "Statistical power",
        [0.80, 0.90]
    )

    treatment = baseline + uplift

    if treatment >= 1:
        st.warning("Treatment rate must be below 100%.")
        return

    average = (baseline + treatment) / 2

    z_alpha = NormalDist().inv_cdf(1 - alpha / 2)
    z_power = NormalDist().inv_cdf(power)

    numerator = (
        z_alpha * sqrt(2 * average * (1 - average))
        +
        z_power * sqrt(
            baseline * (1 - baseline)
            + treatment * (1 - treatment)
        )
    )

    sample_size = ceil(
        numerator ** 2 / uplift ** 2
    )

    a, b = st.columns(2)

    a.metric(
        "Required Merchants Per Group",
        f"{sample_size:,}",
        border=True
    )

    b.metric(
        "Total Required Merchants",
        f"{2 * sample_size:,}",
        border=True
    )

    if 2 * sample_size > total_merchants:
        st.warning(
            f"Required sample exceeds the current "
            f"population of {total_merchants} merchants."
        )

    st.divider()
    st.subheader("A/B Test Result Calculator")

    st.caption(
        "Illustrative input values. "
        "These are not observed experiment results."
    )

    left, right = st.columns(2)

    with left:

        st.markdown("**Control Group**")

        n1 = st.number_input(
            "Control merchants",
            min_value=1, value=250
        )

        s1 = st.number_input(
            "Control resolutions",
            min_value=0, value=100
        )

    with right:

        st.markdown("**Treatment Group**")

        n2 = st.number_input(
            "Treatment merchants",
            min_value=1, value=250
        )

        s2 = st.number_input(
            "Treatment resolutions",
            min_value=0, value=120
        )

    if s1 > n1 or s2 > n2:
        st.error("Resolutions cannot exceed assigned merchants.")
        return

    p1 = s1 / n1
    p2 = s2 / n2

    difference = p2 - p1

    pooled = (s1 + s2) / (n1 + n2)

    standard_error = sqrt(
        pooled * (1 - pooled) * (1 / n1 + 1 / n2)
    )

    p_value = (
        erfc(abs(difference / standard_error) / sqrt(2))
        if standard_error else 1.0
    )

    ci_error = sqrt(
        p1 * (1 - p1) / n1
        + p2 * (1 - p2) / n2
    )

    lower = max(-1, difference - z_alpha * ci_error)
    upper = min(1, difference + z_alpha * ci_error)

    a, b, c, d = st.columns(4)

    a.metric("Control Rate", f"{p1:.2%}", border=True)
    b.metric("Treatment Rate", f"{p2:.2%}", border=True)
    c.metric("Absolute Uplift", f"{difference * 100:+.2f} pp", border=True)
    d.metric("P-value", f"{p_value:.4f}", border=True)

    st.write(
        f"{(1-alpha)*100:.0f}% approximate confidence interval: "
        f"{lower*100:+.2f} to {upper*100:+.2f} percentage points."
    )

    expected = (n1 + n2) / 2

    chi_square = (
        (n1 - expected) ** 2 / expected
        + (n2 - expected) ** 2 / expected
    )

    srm_p = erfc(sqrt(chi_square / 2))

    st.write(
        f"Sample ratio mismatch check: p = {srm_p:.4f}"
    )

    st.subheader("Experiment Recommendation")

    if min(s1, n1-s1, s2, n2-s2) < 10:

        st.warning(
            "Small outcome counts. "
            "Normal approximation may be unreliable."
        )

    elif srm_p < 0.01:

        st.warning(
            "Possible sample ratio mismatch. "
            "Investigate assignment quality."
        )

    elif p_value < alpha and lower > 0:

        st.success(
            "Positive statistical evidence. "
            "Verify guardrails before launching."
        )

    elif p_value < alpha and upper < 0:

        st.error(
            "Evidence of negative treatment impact."
        )

    else:

        st.info(
            "Inconclusive evidence. "
            "Do not conclude that the treatment has no effect."
        )

    st.subheader("Experiment Guardrails")

    st.write(
        "- Incorrect assistant recommendations\n"
        "- Duplicate charge risk\n"
        "- Support escalation rate\n"
        "- Unauthorized actions\n"
        "- Response latency"
    )

    st.caption(
        "Guardrails are not yet measured. "
        "No real product launch decision is implied."
    )
