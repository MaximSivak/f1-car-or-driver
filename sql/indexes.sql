-- Index for first_lap_effect, which looks up lap_times rows with lap = 1 and position = 1.
-- Kept in a separate file so we can measure queries with and without it.

CREATE INDEX IF NOT EXISTS lap_times_lap_position_idx ON lap_times (lap, position);
