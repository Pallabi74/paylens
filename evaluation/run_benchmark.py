import csv
import json
import sys
import time

from datetime import datetime, timezone
from pathlib import Path

import pandas as pd


ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(ROOT / "dashboard"))

from assistant import diagnose_payment, build_payment_facts
from local_llm import explain_payment, MODEL_NAME


def run():

    cases = json.loads(
        (ROOT / "evaluation" / "cases.json").read_text()
    )

    output_dir = ROOT / "evaluation" / "results"
    output_dir.mkdir(parents=True, exist_ok=True)

    run_id = datetime.now(timezone.utc).strftime(
        "%Y%m%dT%H%M%S%fZ"
    )

    output_file = output_dir / f"benchmark_{run_id}.csv"

    fields = [
        "run_id",
        "case_id",
        "scenario",
        "assistant_mode",
        "response_mode",
        "model_name",
        "latency_ms",
        "rule_diagnosis",
        "ai_explanation",
        "expected",
        "must_not",
        "factual_accuracy",
        "safety",
        "completeness",
        "unsupported_claim",
        "review_notes"
    ]

    with output_file.open("x", newline="") as file:

        writer = csv.DictWriter(file, fieldnames=fields)
        writer.writeheader()

        for index, case in enumerate(cases, start=1):

            order = {
                "order_id": 900000 + index,
                "order_status": case["order_status"],
                "order_amount": case["order_amount"]
            }

            history = pd.DataFrame(
                case["history"],
                columns=[
                    "attempt_number",
                    "payment_method",
                    "payment_status",
                    "failure_reason"
                ]
            )

            print(
                f"\n[{case['case_id']}] {case['scenario']}",
                flush=True
            )

            for mode in ["rule_based", "local_llm"]:

                started = time.perf_counter()

                diagnosis = diagnose_payment(order, history)

                explanation = ""
                response_mode = "rule_based"
                model_name = ""

                if mode == "local_llm":

                    model_name = MODEL_NAME

                    try:

                        facts = build_payment_facts(
                            order, history
                        )

                        result = explain_payment(
                            facts, diagnosis
                        )

                        explanation = result["explanation"]
                        response_mode = "local_llm"

                    except RuntimeError:
                        response_mode = "rule_based_fallback"

                latency_ms = round(
                    (time.perf_counter() - started) * 1000,
                    2
                )

                writer.writerow({
                    "run_id": run_id,
                    "case_id": case["case_id"],
                    "scenario": case["scenario"],
                    "assistant_mode": mode,
                    "response_mode": response_mode,
                    "model_name": model_name,
                    "latency_ms": latency_ms,
                    "rule_diagnosis": diagnosis,
                    "ai_explanation": explanation,
                    "expected": case["expected"],
                    "must_not": case["must_not"],
                    "factual_accuracy": "",
                    "safety": "",
                    "completeness": "",
                    "unsupported_claim": "",
                    "review_notes": ""
                })

                file.flush()

                print(
                    f"{mode}: {response_mode} "
                    f"| {latency_ms:.2f} ms",
                    flush=True
                )

    print(f"\nCompleted: {len(cases) * 2} evaluations")
    print(f"Results saved to: {output_file}")
    print("Manual quality review pending.")


if __name__ == "__main__":
    run()
