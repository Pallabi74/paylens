BEGIN;

ALTER TABLE agent_events
ADD COLUMN IF NOT EXISTS model_name TEXT,
ADD COLUMN IF NOT EXISTS latency_ms NUMERIC(12,2)
    CHECK (latency_ms >= 0),
ADD COLUMN IF NOT EXISTS response_mode VARCHAR(24)
    CHECK (response_mode IN (
        'rule_based',
        'local_llm',
        'rule_based_fallback'
    ));

COMMIT;
