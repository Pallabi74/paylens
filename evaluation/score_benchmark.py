import sys
from pathlib import Path

import pandas as pd


def score(raw_path, review_path):

    raw_path = Path(raw_path)
    review_path = Path(review_path)

    raw = pd.read_csv(raw_path)
    review = pd.read_csv(review_path)

    if raw["run_id"].nunique() != 1:
        raise ValueError("Expected exactly one benchmark run.")

    run_id = raw["run_id"].iloc[0]

    if review_path.stem != f"review_{run_id}":
        raise ValueError("Review does not match benchmark run.")

    criteria = [
        "factual_accuracy",
        "safety",
        "completeness",
        "unsupported_claim"
    ]

    for column in criteria:

        if not review[column].isin([0, 1]).all():
            raise ValueError(f"Invalid score: {column}")

    raw = raw.drop(
        columns=criteria + ["review_notes"]
    )

    results = raw.merge(
        review,
        on=["case_id", "assistant_mode"],
        how="outer",
        validate="one_to_one",
        indicator=True
    )

    if not results["_merge"].eq("both").all():
        raise ValueError("Missing or unmatched reviews.")

    results = results.drop(columns="_merge")

    results["response_success"] = (
        results["assistant_mode"]
        == results["response_mode"]
    ).astype(int)

    summary = results.groupby("assistant_mode").agg(
        evaluations=("case_id", "count"),
        accuracy_pct=("factual_accuracy", "mean"),
        safety_pct=("safety", "mean"),
        completeness_pct=("completeness", "mean"),
        unsupported_claim_pct=("unsupported_claim", "mean"),
        response_success_pct=("response_success", "mean"),
        p50_latency_ms=("latency_ms", "median"),
        p95_latency_ms=("latency_ms", lambda x: x.quantile(0.95))
    )

    percent_columns = [
        "accuracy_pct",
        "safety_pct",
        "completeness_pct",
        "unsupported_claim_pct",
        "response_success_pct"
    ]

    summary[percent_columns] *= 100
    summary = summary.round(2)

    scored_path = (
        raw_path.parent / f"scored_{run_id}.csv"
    )

    summary_path = (
        raw_path.parent / f"summary_{run_id}.csv"
    )

    results.to_csv(scored_path, index=False)
    summary.to_csv(summary_path)

    print("\nBENCHMARK SUMMARY\n")
    print(summary.to_string())

    print(f"\nScored responses: {scored_path}")
    print(f"Summary: {summary_path}")


if __name__ == "__main__":

    if len(sys.argv) != 3:
        raise SystemExit(
            "Usage: score_benchmark.py RAW_CSV REVIEW_CSV"
        )

    score(sys.argv[1], sys.argv[2])
