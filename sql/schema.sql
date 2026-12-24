-- Database schema for the F1 project "How much does the starting position decide a Formula 1 race?".
-- Safe to run again: existing tables are dropped first.
-- CASCADE also drops the views and indexes that depend on a table.

-- Tables that reference others first, then the lookup tables.
DROP TABLE IF EXISTS driver_rating CASCADE;
DROP TABLE IF EXISTS pit_stops CASCADE;
DROP TABLE IF EXISTS lap_times CASCADE;
DROP TABLE IF EXISTS qualifying CASCADE;
DROP TABLE IF EXISTS results CASCADE;
DROP TABLE IF EXISTS races CASCADE;
DROP TABLE IF EXISTS status CASCADE;
DROP TABLE IF EXISTS circuits CASCADE;
DROP TABLE IF EXISTS constructors CASCADE;
DROP TABLE IF EXISTS drivers CASCADE;

-- Lookup tables

CREATE TABLE drivers (
    driver_id   INTEGER PRIMARY KEY,
    driver_ref  TEXT NOT NULL,
    code        TEXT,               -- three-letter code, missing for many older drivers
    forename    TEXT NOT NULL,
    surname     TEXT NOT NULL,
    dob         DATE,
    nationality TEXT
);

CREATE TABLE constructors (
    constructor_id  INTEGER PRIMARY KEY,
    constructor_ref TEXT NOT NULL,
    name            TEXT NOT NULL,
    nationality     TEXT
);

CREATE TABLE circuits (
    circuit_id INTEGER PRIMARY KEY,
    name       TEXT NOT NULL,
    location   TEXT,
    country    TEXT,
    lat        DOUBLE PRECISION,
    lng        DOUBLE PRECISION
);

CREATE TABLE races (
    race_id    INTEGER PRIMARY KEY,
    year       INTEGER NOT NULL,
    round      INTEGER NOT NULL,
    circuit_id INTEGER NOT NULL REFERENCES circuits (circuit_id),
    name       TEXT NOT NULL,
    date       DATE NOT NULL
);

CREATE TABLE status (
    status_id INTEGER PRIMARY KEY,
    status    TEXT NOT NULL,
    category  TEXT NOT NULL CHECK (category IN ('finished', 'car', 'driver', 'other'))
);

-- Fact tables

CREATE TABLE results (
    race_id        INTEGER NOT NULL REFERENCES races (race_id),
    driver_id      INTEGER NOT NULL REFERENCES drivers (driver_id),
    constructor_id INTEGER NOT NULL REFERENCES constructors (constructor_id),
    grid           INTEGER NOT NULL,   -- 0 means start from the pit lane
    position_order INTEGER NOT NULL,   -- final classification, also for DNFs
    points         NUMERIC(5, 2) NOT NULL,
    laps           INTEGER NOT NULL,
    milliseconds   INTEGER,            -- race time, NULL if not finished on the lead lap
    status_id      INTEGER NOT NULL REFERENCES status (status_id),
    PRIMARY KEY (race_id, driver_id)
);

CREATE TABLE qualifying (
    race_id        INTEGER NOT NULL REFERENCES races (race_id),
    driver_id      INTEGER NOT NULL REFERENCES drivers (driver_id),
    constructor_id INTEGER NOT NULL REFERENCES constructors (constructor_id),
    position       INTEGER NOT NULL,
    q1_ms          INTEGER,            -- NULL if no time was set
    q2_ms          INTEGER,
    q3_ms          INTEGER,
    PRIMARY KEY (race_id, driver_id)
);

CREATE TABLE lap_times (
    race_id      INTEGER NOT NULL REFERENCES races (race_id),
    driver_id    INTEGER NOT NULL REFERENCES drivers (driver_id),
    lap          INTEGER NOT NULL,
    position     INTEGER NOT NULL,
    milliseconds INTEGER NOT NULL,
    PRIMARY KEY (race_id, driver_id, lap)
);

CREATE TABLE pit_stops (
    race_id      INTEGER NOT NULL REFERENCES races (race_id),
    driver_id    INTEGER NOT NULL REFERENCES drivers (driver_id),
    stop         INTEGER NOT NULL,
    lap          INTEGER NOT NULL,
    milliseconds INTEGER,              -- stop duration, missing for a few stops
    PRIMARY KEY (race_id, driver_id, stop)
);

-- Result of loader/rating.py: driver pace relative to the average ranked driver.

CREATE TABLE driver_rating (
    driver_id INTEGER PRIMARY KEY REFERENCES drivers (driver_id),
    skill_pct DOUBLE PRECISION NOT NULL,  -- % gap to the average ranked driver, negative = faster
    duels     INTEGER NOT NULL,           -- qualifying duels used for this driver
    rank      INTEGER                     -- NULL if too few duels to be ranked
);
