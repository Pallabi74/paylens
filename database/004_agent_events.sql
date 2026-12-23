CREATE TABLE agent_events (
    event_id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    request_id UUID NOT NULL,
    order_id BIGINT NOT NULL REFERENCES orders(order_id),
    event_name VARCHAR(40) NOT NULL
        CHECK (event_name IN (
            'diagnosis_requested',
            'diagnosis_completed',
            'feedback_helpful',
            'feedback_not_helpful'
        )),
    assistant_mode VARCHAR(20) NOT NULL DEFAULT 'rule_based',
    event_time TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (request_id, event_name)
);

CREATE INDEX idx_agent_events_order
ON agent_events(order_id);

CREATE INDEX idx_agent_events_time
ON agent_events(event_time);

CREATE UNIQUE INDEX idx_agent_single_feedback
ON agent_events(request_id)
WHERE event_name IN (
    'feedback_helpful',
    'feedback_not_helpful'
);
