
DROP FUNCTION IF EXISTS create_sim_events_partition(start_date DATE);

CREATE OR REPLACE FUNCTION create_sim_events_partition(start_date DATE)
RETURNS void
LANGUAGE plpgsql
AS $$
DECLARE
    end_date DATE;
    partition_name TEXT;
BEGIN
    end_date := (start_date + INTERVAL '3 months')::date;
     partition_name := 'sim_events_' || to_char(start_date, 'YYYY_MM');
    EXECUTE format(
        'CREATE TABLE IF NOT EXISTS %I PARTITION OF sim_events
         FOR VALUES FROM (%L) TO (%L);',
        partition_name, start_date, end_date
    );

    EXECUTE format(
        'CREATE INDEX IF NOT EXISTS %I ON %I (phone_number);',
        partition_name || '_phone_idx',
        partition_name
    );
END;
$$;
