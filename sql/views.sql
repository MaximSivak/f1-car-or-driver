-- Views for the main question: how much does the starting position decide a race?

-- One row per driver per race: where they started, where they finished.
-- grid = 0 means a start from the pit lane.
CREATE OR REPLACE VIEW start_finish AS
SELECT
    ra.year,
    r.race_id,
    ra.circuit_id,
    r.driver_id,
    r.constructor_id,
    r.grid,
    r.position_order,
    s.category,
    (r.position_order = 1) AS won,
    (r.position_order <= 3) AS podium
FROM results r
JOIN races ra ON ra.race_id = r.race_id
JOIN status s ON s.status_id = r.status_id;


-- Chances by starting position. Pit-lane starts (grid = 0) are left out.
CREATE OR REPLACE VIEW grid_chances AS
SELECT
    grid,
    count(*) AS starts,
    count(*) FILTER (WHERE won) AS wins,
    count(*) FILTER (WHERE podium) AS podiums,
    round(100.0 * count(*) FILTER (WHERE won) / count(*), 1) AS win_pct,
    round(100.0 * count(*) FILTER (WHERE podium) / count(*), 1) AS podium_pct
FROM start_finish
WHERE grid > 0
GROUP BY grid;


-- Per season: how often the race was won from pole and from the top 3.
-- Only winners are read, and every race has exactly one winner.
CREATE OR REPLACE VIEW season_start_effect AS
SELECT
    year,
    count(*) AS races,
    count(*) FILTER (WHERE grid = 1) AS pole_wins,
    round(100.0 * count(*) FILTER (WHERE grid = 1) / count(*), 1) AS pole_win_pct,
    round(100.0 * count(*) FILTER (WHERE grid BETWEEN 1 AND 3) / count(*), 1) AS top3_win_pct
FROM start_finish
WHERE won
GROUP BY year;


-- Per circuit: how much the start decides the result there.
CREATE OR REPLACE VIEW circuit_start_effect AS
WITH winners AS (
    SELECT
        circuit_id,
        count(*) AS races,
        count(*) FILTER (WHERE grid = 1) AS pole_wins,
        count(*) FILTER (WHERE grid BETWEEN 1 AND 3) AS top3_wins,
        max(grid) AS worst_winning_grid
    FROM start_finish
    WHERE won
    GROUP BY circuit_id
),
moves AS (
    -- Finishers only: rank them by grid and by finish inside each race.
    -- Without the retired drivers, a car moving up only because others
    -- dropped out does not count as overtaking.
    SELECT
        circuit_id,
        abs(rank() OVER (PARTITION BY race_id ORDER BY grid)
          - rank() OVER (PARTITION BY race_id ORDER BY position_order)) AS places_changed
    FROM start_finish
    WHERE category = 'finished'
      AND grid > 0
),
avg_moves AS (
    SELECT circuit_id, avg(places_changed) AS avg_places_changed
    FROM moves
    GROUP BY circuit_id
)
SELECT
    w.circuit_id,
    w.races,
    w.pole_wins,
    w.top3_wins,
    w.worst_winning_grid,
    round(100.0 * w.pole_wins / w.races, 1) AS pole_win_pct,
    round(100.0 * w.top3_wins / w.races, 1) AS top3_win_pct,
    round(m.avg_places_changed, 2) AS avg_places_changed
FROM winners w
JOIN avg_moves m ON m.circuit_id = w.circuit_id;


-- Per season and team: how often the team started first, won, and won from pole.
CREATE OR REPLACE VIEW season_team_effect AS
SELECT
    year,
    constructor_id,
    count(*) FILTER (WHERE grid = 1) AS poles,
    count(*) FILTER (WHERE won) AS wins,
    count(*) FILTER (WHERE won AND grid = 1) AS pole_wins
FROM start_finish
GROUP BY year, constructor_id;


-- One row: how often the driver leading after lap 1 went on to win.
-- lap_times has one row per driver per lap; position = 1 on lap 1 is the leader.
CREATE OR REPLACE VIEW first_lap_effect AS
SELECT
    count(*) AS races,
    count(*) FILTER (WHERE sf.won) AS leader_wins,
    round(100.0 * count(*) FILTER (WHERE sf.won) / count(*), 1) AS leader_win_pct
FROM lap_times l
JOIN start_finish sf
  ON sf.race_id = l.race_id
 AND sf.driver_id = l.driver_id
WHERE l.lap = 1
  AND l.position = 1;


-- Gap to the leader on every lap, in seconds.
-- race_clock: each driver's total race time after each lap (running sum of lap times).
-- The leader on a lap is the driver with the smallest total time; gap = mine - leader's.
CREATE OR REPLACE VIEW lap_gap AS
WITH race_clock AS (
    SELECT race_id, driver_id, lap, position,
           sum(milliseconds) OVER (PARTITION BY race_id, driver_id ORDER BY lap) AS elapsed_ms
    FROM lap_times
)
SELECT race_id, driver_id, lap, position,
       round((elapsed_ms - min(elapsed_ms) OVER (PARTITION BY race_id, lap)) / 1000.0, 1) AS gap_s
FROM race_clock;


-- Wins from 11th on the grid or further back, and whether a safety car came out in that race.
CREATE OR REPLACE VIEW comeback_wins AS
SELECT w.race_id, w.driver_id, w.grid,
       EXISTS (SELECT 1 FROM safety_cars s WHERE s.race_id = w.race_id) AS had_safety_car
FROM start_finish w
WHERE w.won AND w.grid >= 11;
