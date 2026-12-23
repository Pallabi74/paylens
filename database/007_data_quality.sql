CREATE OR REPLACE VIEW data_quality_checks AS

WITH order_payment AS (
    SELECT
        o.order_id,
        o.order_status,
        COUNT(*) FILTER (
            WHERE p.payment_status = 'SUCCESS'
        ) AS successful_attempts

    FROM orders o

    LEFT JOIN payment_attempts p
        ON p.order_id = o.order_id

    GROUP BY
        o.order_id,
        o.order_status
),

attempt_sequence AS (
    SELECT
        order_id,
        COUNT(*) AS attempts,
        COUNT(DISTINCT attempt_number) AS distinct_attempts,
        MIN(attempt_number) AS first_attempt,
        MAX(attempt_number) AS last_attempt

    FROM payment_attempts
    GROUP BY order_id
),

checks AS (

    SELECT
        'Orders without valid merchants' AS check_name,
        'Orders' AS scope,
        'Critical' AS severity,
        COUNT(*) AS records_checked,
        COUNT(*) FILTER (
            WHERE m.merchant_id IS NULL
        ) AS violations

    FROM orders o

    LEFT JOIN merchants m
        ON m.merchant_id = o.merchant_id

    UNION ALL

    SELECT
        'Orphan payment attempts',
        'Payments',
        'Critical',
        COUNT(*),
        COUNT(*) FILTER (
            WHERE o.order_id IS NULL
        )

    FROM payment_attempts p

    LEFT JOIN orders o
        ON o.order_id = p.order_id

    UNION ALL

    SELECT
        'Invalid order amounts',
        'Orders',
        'Critical',
        COUNT(*),
        COUNT(*) FILTER (
            WHERE order_amount IS NULL
                OR order_amount <= 0
        )

    FROM orders

    UNION ALL

    SELECT
        'Payment and order status mismatch',
        'Orders',
        'Critical',
        COUNT(*),
        COUNT(*) FILTER (
            WHERE
                (order_status = 'PAID'
                    AND successful_attempts <> 1)
                OR
                (order_status <> 'PAID'
                    AND successful_attempts <> 0)
        )

    FROM order_payment

    UNION ALL

    SELECT
        'Invalid payment attempt sequence',
        'Orders with attempts',
        'High',
        COUNT(*),
        COUNT(*) FILTER (
            WHERE first_attempt <> 1
                OR last_attempt <> attempts
                OR distinct_attempts <> attempts
        )

    FROM attempt_sequence

    UNION ALL

    SELECT
        'Payment attempted before order creation',
        'Payments',
        'High',
        COUNT(*),
        COUNT(*) FILTER (
            WHERE p.attempted_at < o.created_at
        )

    FROM payment_attempts p

    JOIN orders o
        ON o.order_id = p.order_id

    UNION ALL

    SELECT
        'Completion before payment attempt',
        'Completed attempts',
        'High',
        COUNT(*),
        COUNT(*) FILTER (
            WHERE completed_at < attempted_at
        )

    FROM payment_attempts
    WHERE completed_at IS NOT NULL

    UNION ALL

    SELECT
        'Order before merchant registration',
        'Orders',
        'High',
        COUNT(*),
        COUNT(*) FILTER (
            WHERE o.created_at < m.registered_at
        )

    FROM orders o

    JOIN merchants m
        ON m.merchant_id = o.merchant_id

    UNION ALL

    SELECT
        'Assistant event without matching request',
        'Assistant events',
        'High',
        COUNT(*),
        COUNT(*) FILTER (
            WHERE NOT EXISTS (
                SELECT 1
                FROM agent_events req
                WHERE req.request_id = e.request_id
                    AND req.order_id = e.order_id
                    AND req.assistant_mode = e.assistant_mode
                    AND req.event_name = 'diagnosis_requested'
                    AND req.event_time <= e.event_time
            )
        )

    FROM agent_events e
    WHERE e.event_name <> 'diagnosis_requested'

    UNION ALL

    SELECT
        'Feedback without matching completion',
        'Assistant feedback',
        'High',
        COUNT(*),
        COUNT(*) FILTER (
            WHERE NOT EXISTS (
                SELECT 1
                FROM agent_events done
                WHERE done.request_id = e.request_id
                    AND done.order_id = e.order_id
                    AND done.assistant_mode = e.assistant_mode
                    AND done.event_name = 'diagnosis_completed'
                    AND done.event_time <= e.event_time
            )
        )

    FROM agent_events e
    WHERE e.event_name IN (
        'feedback_helpful',
        'feedback_not_helpful'
    )
)

SELECT
    check_name,
    scope,
    severity,
    records_checked,
    violations,

    ROUND(
        100.0 * violations
        / NULLIF(records_checked, 0), 4
    ) AS violation_rate_pct,

    CASE
        WHEN records_checked = 0 THEN 'NOT_APPLICABLE'
        WHEN violations = 0 THEN 'PASS'
        ELSE 'FAIL'
    END AS status

FROM checks;
