BEGIN;

DO $$
DECLARE
    target_order BIGINT;
    failed_checks INTEGER;
    detected_violations BIGINT;
BEGIN

    SELECT COUNT(*)
    INTO failed_checks
    FROM data_quality_checks
    WHERE status = 'FAIL';

    IF failed_checks <> 0 THEN
        RAISE EXCEPTION 'Baseline validation failed';
    END IF;

    RAISE NOTICE 'PASS: Baseline data validation';

    SELECT order_id
    INTO target_order
    FROM orders
    WHERE order_status = 'PAID'
    ORDER BY order_id
    LIMIT 1;

    IF target_order IS NULL THEN
        RAISE EXCEPTION 'No eligible test order';
    END IF;

    UPDATE orders
    SET order_status = 'EXPIRED'
    WHERE order_id = target_order;

    SELECT violations
    INTO detected_violations
    FROM data_quality_checks
    WHERE check_name = 'Payment and order status mismatch'
      AND status = 'FAIL';

    IF detected_violations IS DISTINCT FROM 1 THEN
        RAISE EXCEPTION
            'Expected one payment-order mismatch';
    END IF;

    RAISE NOTICE 'PASS: Payment-order mismatch detected';

END;
$$;

ROLLBACK;

DO $$
BEGIN

    IF EXISTS (
        SELECT 1
        FROM data_quality_checks
        WHERE status = 'FAIL'
    ) THEN
        RAISE EXCEPTION 'Data restoration failed';
    END IF;

    RAISE NOTICE 'PASS: Original data restored';

END;
$$;
