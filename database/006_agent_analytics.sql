BEGIN;

CREATE OR REPLACE VIEW agent_request_metrics AS
SELECT
    req.request_id,
    req.order_id,
    req.assistant_mode,
    req.event_time AS requested_at,
    done.event_time AS completed_at,
    done.response_mode,
    done.model_name,
    done.latency_ms,
    fb.event_name AS feedback

FROM agent_events req

LEFT JOIN agent_events done
    ON done.request_id = req.request_id
    AND done.order_id = req.order_id
    AND done.assistant_mode = req.assistant_mode
    AND done.event_name = 'diagnosis_completed'

LEFT JOIN agent_events fb
    ON fb.request_id = req.request_id
    AND fb.order_id = req.order_id
    AND fb.assistant_mode = req.assistant_mode
    AND done.event_id IS NOT NULL
    AND fb.event_name IN (
        'feedback_helpful',
        'feedback_not_helpful'
    )

WHERE req.event_name = 'diagnosis_requested';


CREATE OR REPLACE VIEW agent_mode_metrics AS
WITH mode_stats AS (
    SELECT
        assistant_mode,

        COUNT(*) AS requests,

        COUNT(completed_at) AS completed_requests,

        COUNT(feedback) AS rated_requests,

        COUNT(*) FILTER (
            WHERE feedback = 'feedback_helpful'
        ) AS helpful_requests,

        COUNT(latency_ms) AS latency_samples,

        PERCENTILE_CONT(0.50)
            WITHIN GROUP (
                ORDER BY latency_ms::double precision
            ) AS p50_latency_ms,

        PERCENTILE_CONT(0.95)
            WITHIN GROUP (
                ORDER BY latency_ms::double precision
            ) AS p95_latency_ms,

        COUNT(*) FILTER (
            WHERE response_mode = 'local_llm'
        ) AS ai_responses,

        COUNT(*) FILTER (
            WHERE response_mode = 'rule_based_fallback'
        ) AS fallbacks

    FROM agent_request_metrics
    GROUP BY assistant_mode
)

SELECT
    assistant_mode,
    requests,
    completed_requests,

    ROUND(
        100.0 * completed_requests
        / NULLIF(requests, 0), 2
    ) AS completion_rate_pct,

    rated_requests,

    ROUND(
        100.0 * rated_requests
        / NULLIF(completed_requests, 0), 2
    ) AS feedback_coverage_pct,

    ROUND(
        100.0 * helpful_requests
        / NULLIF(rated_requests, 0), 2
    ) AS helpfulness_pct,

    latency_samples,

    ROUND(p50_latency_ms::numeric, 2)
        AS p50_latency_ms,

    ROUND(p95_latency_ms::numeric, 2)
        AS p95_latency_ms,

    ai_responses,
    fallbacks,

    CASE WHEN assistant_mode = 'local_llm'
        THEN ROUND(
            100.0 * ai_responses
            / NULLIF(requests, 0), 2
        )
    END AS ai_success_rate_pct,

    CASE WHEN assistant_mode = 'local_llm'
        THEN ROUND(
            100.0 * fallbacks
            / NULLIF(requests, 0), 2
        )
    END AS fallback_rate_pct

FROM mode_stats;

COMMIT;
