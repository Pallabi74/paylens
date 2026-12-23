CREATE TABLE payment_attempts (
    payment_id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    order_id BIGINT NOT NULL REFERENCES orders(order_id),
    attempt_number INTEGER NOT NULL CHECK (attempt_number > 0),
    payment_method VARCHAR(30) NOT NULL,
    payment_status VARCHAR(20) NOT NULL
        CHECK (payment_status IN ('SUCCESS', 'FAILED', 'PENDING', 'USER_DROPPED')),
    failure_reason VARCHAR(100),
    attempted_at TIMESTAMPTZ NOT NULL,
    completed_at TIMESTAMPTZ,
    UNIQUE (order_id, attempt_number),
    CHECK (completed_at >= attempted_at)
);
