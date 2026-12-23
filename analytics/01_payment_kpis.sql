SELECT
    payment_method,
    COUNT(*) AS total_attempts,
    COUNT(*) FILTER (
        WHERE payment_status = 'SUCCESS'
    ) AS successful_attempts,
    ROUND(
        100.0 * COUNT(*) FILTER (
            WHERE payment_status = 'SUCCESS'
        )
        / NULLIF(COUNT(*) FILTER (
            WHERE payment_status <> 'PENDING'
        ), 0), 2
    ) AS success_rate
FROM payment_attempts
GROUP BY payment_method
ORDER BY success_rate DESC;

WITH order_history AS (
    SELECT
        o.order_id,
        o.order_status,
        o.order_amount,
        MIN(p.attempt_number) FILTER (
            WHERE p.payment_status = 'FAILED'
        ) AS first_failed_attempt,
        MAX(p.attempt_number) FILTER (
            WHERE p.payment_status = 'SUCCESS'
        ) AS successful_attempt
    FROM orders o
    JOIN payment_attempts p
        ON o.order_id = p.order_id
    GROUP BY
        o.order_id,
        o.order_status,
        o.order_amount
),
recovery AS (
    SELECT *,
        CASE
            WHEN order_status = 'PAID'
                AND successful_attempt > first_failed_attempt
            THEN 1
            ELSE 0
        END AS recovered
    FROM order_history
    WHERE first_failed_attempt IS NOT NULL
)
SELECT
    COUNT(*) AS orders_with_failure,
    SUM(recovered) AS recovered_orders,
    ROUND(
        100.0 * SUM(recovered) / NULLIF(COUNT(*), 0), 2
    ) AS recovery_rate,
    SUM(order_amount) FILTER (
        WHERE recovered = 1
    ) AS recovered_order_value
FROM recovery;

SELECT
    failure_reason,
    COUNT(*) AS failure_count,
    ROUND(
        100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 2
    ) AS failure_share
FROM payment_attempts
WHERE payment_status = 'FAILED'
GROUP BY failure_reason
ORDER BY failure_count DESC;
WITH order_funnel AS (
    SELECT
        o.order_id,
        o.order_status,
        COUNT(p.payment_id) AS attempts
    FROM orders o
    LEFT JOIN payment_attempts p
        ON o.order_id = p.order_id
    GROUP BY o.order_id, o.order_status
)
SELECT
    COUNT(*) AS total_orders,
    COUNT(*) FILTER (WHERE attempts > 0) AS attempted_orders,
    COUNT(*) FILTER (WHERE order_status = 'PAID') AS paid_orders,
    ROUND(
        100.0 * COUNT(*) FILTER (WHERE order_status = 'PAID')
        / NULLIF(COUNT(*), 0), 2
    ) AS conversion_rate
FROM order_funnel;
