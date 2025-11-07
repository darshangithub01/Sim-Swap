
CREATE TABLE IF NOT EXISTS sim_events (
    event_id       BIGSERIAL NOT NULL,
    phone_number   VARCHAR(20),
    event_code     VARCHAR(50),
    event_time       TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT timezone('utc', now()),
    previous_sim_id VARCHAR(50),
    current_sim_id  VARCHAR(50),
    new_phone_number VARCHAR(20),
    is_sim_swap    BOOLEAN,
    PRIMARY KEY (event_id, event_time)
) PARTITION BY RANGE (event_time);
