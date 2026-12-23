CREATE TABLE merchants (
    merchant_id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    merchant_name VARCHAR(100) NOT NULL,
    industry VARCHAR(50) NOT NULL,
    registered_at TIMESTAMPTZ NOT NULL
);

