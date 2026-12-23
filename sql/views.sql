-- Teammate comparison views. Teammates share a car, so the gap between them
-- measures the drivers, not the cars.

-- Step 1 for qualifying: every team-race with exactly 2 drivers, the latest
-- session where both set a time, and whether both times pass the 107% rule.
-- teammate_pairs below keeps only the valid rows; the loader uses this view
-- to log how many team-races were skipped and why.
CREATE OR REPLACE VIEW teammate_pairs_checked AS
WITH team_size AS (
    SELECT race_id, constructor_id, count(*) AS drivers
    FROM qualifying
    GROUP BY race_id, constructor_id
),
best AS (
    -- Fastest time of each session in each race, over all drivers.
    SELECT race_id, min(q1_ms) AS best_q1, min(q2_ms) AS best_q2, min(q3_ms) AS best_q3
    FROM qualifying
    GROUP BY race_id
),
pairs AS (
    SELECT
        a.race_id,
        a.constructor_id,
        a.driver_id AS driver_a,
        b.driver_id AS driver_b,
        CASE
            WHEN a.q3_ms IS NOT NULL AND b.q3_ms IS NOT NULL THEN 'Q3'
            WHEN a.q2_ms IS NOT NULL AND b.q2_ms IS NOT NULL THEN 'Q2'
            WHEN a.q1_ms IS NOT NULL AND b.q1_ms IS NOT NULL THEN 'Q1'
        END AS session,          -- NULL: no session where both set a time
        a.q1_ms AS a_q1, a.q2_ms AS a_q2, a.q3_ms AS a_q3,
        b.q1_ms AS b_q1, b.q2_ms AS b_q2, b.q3_ms AS b_q3
    FROM qualifying a
    JOIN qualifying b
      ON b.race_id = a.race_id
     AND b.constructor_id = a.constructor_id
     AND a.driver_id < b.driver_id            -- each pair once, and no row paired with itself
    JOIN team_size t
      ON t.race_id = a.race_id
     AND t.constructor_id = a.constructor_id
    WHERE t.drivers = 2
),
timed AS (
    -- Pick the times and the session best that belong to the chosen session.
    SELECT
        p.race_id, p.constructor_id, p.driver_a, p.driver_b, p.session,
        CASE p.session WHEN 'Q3' THEN p.a_q3 WHEN 'Q2' THEN p.a_q2 WHEN 'Q1' THEN p.a_q1 END AS time_a_ms,
        CASE p.session WHEN 'Q3' THEN p.b_q3 WHEN 'Q2' THEN p.b_q2 WHEN 'Q1' THEN p.b_q1 END AS time_b_ms,
        CASE p.session WHEN 'Q3' THEN s.best_q3 WHEN 'Q2' THEN s.best_q2 WHEN 'Q1' THEN s.best_q1 END AS best_ms
    FROM pairs p
    JOIN best s ON s.race_id = p.race_id
)
SELECT
    r.year,
    t.race_id,
    t.constructor_id,
    t.driver_a,
    t.driver_b,
    t.session,
    t.time_a_ms,
    t.time_b_ms,
    (t.time_a_ms <= 1.07 * t.best_ms AND t.time_b_ms <= 1.07 * t.best_ms) AS within_107
FROM timed t
JOIN races r ON r.race_id = t.race_id;


-- Qualifying duels: valid pairs only. Negative gap_pct = driver A was faster.
CREATE OR REPLACE VIEW teammate_pairs AS
SELECT
    year,
    race_id,
    constructor_id,
    driver_a,
    driver_b,
    session,
    time_a_ms,
    time_b_ms,
    100.0 * (time_a_ms - time_b_ms) / time_b_ms AS gap_pct
FROM teammate_pairs_checked
WHERE session IS NOT NULL
  AND within_107;


-- Race duels. winner_id is NULL when the race does not count:
-- a car failure, an 'other' status, or both drivers retiring.
CREATE OR REPLACE VIEW teammate_race_pairs AS
WITH team_size AS (
    SELECT race_id, constructor_id, count(*) AS drivers
    FROM results
    GROUP BY race_id, constructor_id
),
pairs AS (
    SELECT
        a.race_id,
        a.constructor_id,
        a.driver_id AS driver_a,
        b.driver_id AS driver_b,
        a.position_order AS position_a,
        b.position_order AS position_b,
        sa.category AS category_a,
        sb.category AS category_b
    FROM results a
    JOIN results b
      ON b.race_id = a.race_id
     AND b.constructor_id = a.constructor_id
     AND a.driver_id < b.driver_id
    JOIN team_size t
      ON t.race_id = a.race_id
     AND t.constructor_id = a.constructor_id
    JOIN status sa ON sa.status_id = a.status_id
    JOIN status sb ON sb.status_id = b.status_id
    WHERE t.drivers = 2
)
SELECT
    r.year,
    p.race_id,
    p.constructor_id,
    p.driver_a,
    p.driver_b,
    p.category_a,
    p.category_b,
    CASE
        WHEN p.category_a = 'finished' AND p.category_b = 'finished' THEN
            CASE WHEN p.position_a < p.position_b THEN p.driver_a ELSE p.driver_b END
        WHEN p.category_a = 'finished' AND p.category_b = 'driver' THEN p.driver_a
        WHEN p.category_a = 'driver' AND p.category_b = 'finished' THEN p.driver_b
    END AS winner_id
FROM pairs p
JOIN races r ON r.race_id = p.race_id;
