import pandas as pd


def diagnose_payment(order, history):

    status = str(order["order_status"])

    details = [f"Order status: {status}."]

    if history.empty:

        details.append("No payment attempt is recorded.")

        if status == "PAID":
            details.append(
                "Paid status without payment history requires "
                "reconciliation. Do not initiate another payment."
            )
        else:
            details.append("Investigate checkout initiation.")

        return " ".join(details)

    successful = history[
        history["payment_status"].eq("SUCCESS")
    ]

    failed = history[
        history["payment_status"].eq("FAILED")
    ]

    pending = history[
        history["payment_status"].eq("PENDING")
    ]

    dropped = history[
        history["payment_status"].eq("USER_DROPPED")
    ]

    if not successful.empty:

        details.append(
            f"Successful attempts recorded: {len(successful)}."
        )

    if not failed.empty:

        failures = []

        for _, row in failed.iterrows():

            reason = row.get("failure_reason")

            if pd.isna(reason):
                reason = "Reason unavailable"
            else:
                reason = str(reason).replace("_", " ")

            failures.append(
                f"Attempt {row['attempt_number']}: {reason}"
            )

        details.append(
            f"Failed attempts: {len(failed)}. "
            + "; ".join(failures) + "."
        )

    if not pending.empty:

        details.append(
            f"Pending attempts: {len(pending)}. "
            "Verify final payment status."
        )

    if not dropped.empty:

        details.append(
            f"Customer-dropped attempts: {len(dropped)}."
        )

    if status == "PAID":

        if successful.empty:

            details.append(
                "Paid order has no recorded successful attempt. "
                "Reconcile the payment and order records."
            )

        elif not failed.empty:

            first_success = successful["attempt_number"].min()

            if failed["attempt_number"].lt(first_success).any():

                details.append(
                    "A successful payment followed a failed attempt."
                )

        if len(successful) > 1:

            details.append(
                "Multiple successful attempts require reconciliation."
            )

        details.append(
            "Do not initiate another payment because of "
            "duplicate-charge risk. Verify fulfillment separately."
        )

    elif not successful.empty:

        details.append(
            "A successful payment exists but the order is "
            "not marked as paid. Reconcile the records "
            "before any further payment action."
        )

    elif not pending.empty:

        details.append(
            "Do not initiate another payment until "
            "the pending status is resolved."
        )

    elif status in ["CANCELLED", "EXPIRED"]:

        details.append(
            "The final order status must be considered separately "
            "from the recorded payment failure reasons. "
            "Verify eligibility before any further action."
        )

    else:

        details.append(
            "Review the payment history and investigate "
            "the incomplete checkout journey."
        )

    return " ".join(details)
