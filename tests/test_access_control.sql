BEGIN;

SET LOCAL ROLE paylens_runtime;

DO $$
DECLARE
    target_order BIGINT;
BEGIN

    SELECT order_id
    INTO target_order
    FROM public.orders
    ORDER BY order_id
    LIMIT 1;

    IF target_order IS NULL THEN
        RAISE EXCEPTION 'No test order found';
    END IF;

    RAISE NOTICE 'PASS: Payment records readable';

    BEGIN

        UPDATE public.orders
        SET order_status = 'EXPIRED'
        WHERE FALSE;

        RAISE EXCEPTION 'FAIL: Order update permitted';

    EXCEPTION
        WHEN insufficient_privilege THEN
            RAISE NOTICE 'PASS: Order update blocked';

    END;

    BEGIN

        DELETE FROM public.orders
        WHERE FALSE;

        RAISE EXCEPTION 'FAIL: Order deletion permitted';

    EXCEPTION
        WHEN insufficient_privilege THEN
            RAISE NOTICE 'PASS: Order deletion blocked';

    END;

    IF has_schema_privilege(
        current_user,
        'public',
        'CREATE'
    ) THEN
        RAISE EXCEPTION 'FAIL: Schema creation permitted';
    END IF;

    RAISE NOTICE 'PASS: Public schema creation blocked';

    INSERT INTO public.agent_events (
        request_id,
        order_id,
        event_name,
        assistant_mode
    )
    VALUES (
        '00000000-0000-4000-8000-000000000046',
        target_order,
        'diagnosis_requested',
        'rule_based'
    );

    RAISE NOTICE 'PASS: Assistant event insert allowed';

    IF has_table_privilege(
        current_user,
        'public.agent_events',
        'DELETE'
    ) THEN
        RAISE EXCEPTION 'FAIL: Assistant event deletion permitted';
    END IF;

    RAISE NOTICE 'PASS: Assistant event deletion blocked';

END;
$$;

ROLLBACK;
