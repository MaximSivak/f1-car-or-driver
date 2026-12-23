-- Indexes for the teammate self-joins (race_id + constructor_id) and for
-- per-driver lookups. No separate race_id index: the primary keys
-- (race_id, driver_id) already start with race_id.
-- Kept in a separate file so we can measure queries with and without them.

CREATE INDEX IF NOT EXISTS results_race_constructor_idx    ON results    (race_id, constructor_id);
CREATE INDEX IF NOT EXISTS results_driver_idx              ON results    (driver_id);
CREATE INDEX IF NOT EXISTS qualifying_race_constructor_idx ON qualifying (race_id, constructor_id);
CREATE INDEX IF NOT EXISTS qualifying_driver_idx           ON qualifying (driver_id);
