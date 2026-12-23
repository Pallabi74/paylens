CREATE TABLE orders (
    order_id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    merchant_id BIGINT NOT NULL REFERENCES merchants(merchant_id),
    order_amount NUMERIC(12,2) NOT NULL CHECK (order_amount > 0),
    order_status VARCHAR(20) NOT NULL
        CHECK (order_status IN ('CREATED', 'PAID', 'CANCELLED', 'EXPIRED')),
    created_at TIMESTAMPTZ NOT NULL
);
