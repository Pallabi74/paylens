BEGIN;

DO $$
BEGIN

    IF NOT EXISTS (
        SELECT 1
        FROM pg_roles
        WHERE rolname = 'paylens_runtime'
    ) THEN

        CREATE ROLE paylens_runtime
            NOLOGIN
            NOSUPERUSER
            NOCREATEDB
            NOCREATEROLE
            NOREPLICATION
            NOBYPASSRLS;

    END IF;

END;
$$;

GRANT USAGE ON SCHEMA public
TO paylens_runtime;

GRANT SELECT ON
    public.merchants,
    public.orders,
    public.payment_attempts,
    public.agent_events,
    public.agent_mode_metrics,
    public.agent_request_metrics,
    public.data_quality_checks
TO paylens_runtime;

GRANT INSERT ON public.agent_events
TO paylens_runtime;

DO $$
DECLARE
    event_sequence TEXT;
BEGIN

    SELECT pg_get_serial_sequence(
        'public.agent_events',
        'event_id'
    )
    INTO event_sequence;

    IF event_sequence IS NOT NULL THEN

        EXECUTE format(
            'GRANT USAGE ON SEQUENCE %s TO paylens_runtime',
            event_sequence
        );

    END IF;

END;
$$;

COMMIT;
