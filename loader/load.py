"""Loader: download the RaceData archive, inspect it, clean it and load it into PostgreSQL.

Run inside Docker:  docker compose up loader
The paths below are relative: run from a folder that contains data/ and sql/.
"""

import os
import time
import zipfile
from pathlib import Path

import pandas as pd
import psycopg
import requests

from rating import compute_rating

DATA_URL = "https://github.com/TracingInsights/RaceData/releases/latest/download/data.zip"
RAW_DIR = Path("data/raw")
ZIP_PATH = RAW_DIR / "data.zip"
SQL_DIR = Path("sql")

TABLES = [
    "drivers", "constructors", "circuits", "races", "results",
    "qualifying", "lap_times", "pit_stops", "status",
]

SEASON_FROM = int(os.getenv("SEASON_FROM", "1994"))
SEASON_TO = int(os.getenv("SEASON_TO", "2024"))
RATING_FROM = int(os.getenv("RATING_FROM", "2003"))  # 1996-2002 have little qualifying data

# Columns we keep from each CSV and their names in the database.
# Columns that are not listed here are dropped.
COLUMNS = {
    "drivers": {
        "driverId": "driver_id", "driverRef": "driver_ref", "code": "code",
        "forename": "forename", "surname": "surname", "dob": "dob",
        "nationality": "nationality",
    },
    "constructors": {
        "constructorId": "constructor_id", "constructorRef": "constructor_ref",
        "name": "name", "nationality": "nationality",
    },
    "circuits": {
        "circuitId": "circuit_id", "name": "name", "location": "location",
        "country": "country", "lat": "lat", "lng": "lng",
    },
    "races": {
        "raceId": "race_id", "year": "year", "round": "round",
        "circuitId": "circuit_id", "name": "name", "date": "date",
    },
    "status": {"statusId": "status_id", "status": "status"},
    "results": {
        "raceId": "race_id", "driverId": "driver_id", "constructorId": "constructor_id",
        "grid": "grid", "positionOrder": "position_order", "points": "points",
        "laps": "laps", "milliseconds": "milliseconds", "statusId": "status_id",
    },
    "qualifying": {
        "raceId": "race_id", "driverId": "driver_id", "constructorId": "constructor_id",
        "position": "position", "q1": "q1_ms", "q2": "q2_ms", "q3": "q3_ms",
    },
    "lap_times": {
        "raceId": "race_id", "driverId": "driver_id", "lap": "lap",
        "position": "position", "milliseconds": "milliseconds",
    },
    "pit_stops": {
        "raceId": "race_id", "driverId": "driver_id", "stop": "stop",
        "lap": "lap", "milliseconds": "milliseconds",
    },
}

# Lookup tables first, fact tables after them (facts reference lookups).
LOOKUPS = ["drivers", "constructors", "circuits", "races", "status"]
FACTS = ["results", "qualifying", "lap_times", "pit_stops"]


def download():
    """Download data.zip into data/raw/, unless it is already there."""
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    if ZIP_PATH.exists():
        print(f"Archive already exists, skipping download: {ZIP_PATH}")
        return
    print(f"Downloading {DATA_URL} ...")
    response = requests.get(DATA_URL, timeout=120)
    response.raise_for_status()  # stop with an error on 404, 500, ...
    ZIP_PATH.write_bytes(response.content)
    print(f"Saved {ZIP_PATH} ({len(response.content) / 1e6:.1f} MB)")


def extract():
    """Unzip data.zip into data/raw/."""
    with zipfile.ZipFile(ZIP_PATH) as archive:
        archive.extractall(RAW_DIR)
    print(f"Extracted archive into {RAW_DIR}")


def read_table(name):
    """Read one CSV. Only '\\N' marks a missing value in the Ergast format,
    so pandas must not treat other text such as 'NA' as missing."""
    return pd.read_csv(RAW_DIR / f"{name}.csv", na_values=["\\N"], keep_default_na=False)


def inspect():
    """Print the number of rows and columns of each table we need."""
    print("\nTable              rows  cols")
    for name in TABLES:
        df = read_table(name)
        print(f"{name:<14} {len(df):>8}  {len(df.columns):>4}")


def coverage():
    """Print per-season counts and flag seasons with incomplete qualifying."""
    races = read_table("races")
    races = races[(races["year"] >= SEASON_FROM) & (races["year"] <= SEASON_TO)]

    # Number of races in the calendar of each season.
    summary = races.groupby("year").size().to_frame("races")

    # Races that have at least one qualifying row.
    qualifying = read_table("qualifying").merge(races[["raceId", "year"]], on="raceId")
    summary["races_with_quali"] = qualifying.groupby("year")["raceId"].nunique()

    # Row counts of the fact tables per season.
    summary["qualifying"] = qualifying.groupby("year").size()
    for name in ["results", "lap_times", "pit_stops"]:
        df = read_table(name).merge(races[["raceId", "year"]], on="raceId")
        summary[name] = df.groupby("year").size()

    summary = summary.fillna(0).astype(int)
    summary["flag"] = ""
    summary.loc[summary["races_with_quali"] < 0.9 * summary["races"], "flag"] = "<90% quali"

    print(f"\nCoverage by season, {SEASON_FROM}-{SEASON_TO}")
    print(summary.to_string())
    print("\nTotal:")
    print(summary.drop(columns="flag").sum().to_string())


def time_to_ms(text):
    """Convert a lap time such as '1:26.572' to milliseconds (86572)."""
    if pd.isna(text):
        return pd.NA
    minutes, seconds = text.split(":")
    return round((int(minutes) * 60 + float(seconds)) * 1000)


def drop_unknown(df, table, column, valid_ids):
    """Keep only rows whose id exists in the lookup table; log how many were dropped."""
    known = df[column].isin(valid_ids)
    print(f"  {table:<11} unknown {column:<15} dropped {(~known).sum():>7}")
    return df[known]


def clean():
    """Return a dict {table name: clean DataFrame}, ready to be loaded."""
    tables = {}
    for name, columns in COLUMNS.items():
        tables[name] = read_table(name)[list(columns)].rename(columns=columns)

    # Text dates become real dates.
    tables["drivers"]["dob"] = pd.to_datetime(tables["drivers"]["dob"]).dt.date
    tables["races"]["date"] = pd.to_datetime(tables["races"]["date"]).dt.date

    # Every status must have a category in sql/status_category.csv.
    categories = pd.read_csv(SQL_DIR / "status_category.csv")
    status = tables["status"].merge(categories, on="status", how="left")
    missing = status.loc[status["category"].isna(), "status"].tolist()
    if missing:
        raise ValueError(f"Statuses without a category in sql/status_category.csv: {missing}")
    tables["status"] = status

    # Qualifying times: text '1:26.572' -> integer milliseconds.
    # Int64 (capital I) is an integer column that can hold missing values.
    for col in ["q1_ms", "q2_ms", "q3_ms"]:
        tables["qualifying"][col] = tables["qualifying"][col].map(time_to_ms).astype("Int64")
    # These columns have gaps somewhere in the CSV, so pandas read them as floats (1.0).
    tables["results"]["grid"] = tables["results"]["grid"].astype("Int64")
    tables["results"]["milliseconds"] = tables["results"]["milliseconds"].astype("Int64")
    tables["pit_stops"]["milliseconds"] = tables["pit_stops"]["milliseconds"].astype("Int64")

    # Races: only the chosen seasons. Lookup tables are kept whole.
    all_races = tables["races"]
    season = all_races["year"].between(SEASON_FROM, SEASON_TO)
    tables["races"] = all_races[season]
    print(f"\nRaces in {SEASON_FROM}-{SEASON_TO}: {season.sum()} of {len(all_races)}")

    # Fact tables: drop rows with unknown ids, then keep only the chosen seasons.
    print("Foreign key checks:")
    for name in FACTS:
        df = tables[name]
        df = drop_unknown(df, name, "race_id", all_races["race_id"])
        df = drop_unknown(df, name, "driver_id", tables["drivers"]["driver_id"])
        if "constructor_id" in df.columns:
            df = drop_unknown(df, name, "constructor_id", tables["constructors"]["constructor_id"])
        if "status_id" in df.columns:
            df = drop_unknown(df, name, "status_id", tables["status"]["status_id"])
        tables[name] = df[df["race_id"].isin(tables["races"]["race_id"])]
        print(f"  {name:<11} outside seasons, not loaded  {len(df) - len(tables[name]):>7}")

    return tables


def load(tables):
    """Create the tables from sql/schema.sql and fill them with COPY, in one transaction."""
    print("\nLoading into PostgreSQL:")
    total_start = time.perf_counter()
    connection = psycopg.connect(
        host=os.environ["POSTGRES_HOST"],
        dbname=os.environ["POSTGRES_DB"],
        user=os.environ["POSTGRES_USER"],
        password=os.environ["POSTGRES_PASSWORD"],
    )
    # 'with connection' = one transaction: COMMIT at the end if everything worked,
    # ROLLBACK if any error happened, so the database never stays half loaded.
    with connection:
        connection.execute((SQL_DIR / "schema.sql").read_text())
        for name in LOOKUPS + FACTS:
            copy_table(connection, name, tables[name])

        start = time.perf_counter()
        connection.execute((SQL_DIR / "indexes.sql").read_text())
        connection.execute((SQL_DIR / "views.sql").read_text())
        connection.execute("ANALYZE")  # refresh table statistics for the query planner
        print(f"  indexes, views, ANALYZE      {time.perf_counter() - start:6.2f} s")

        log_start_effect(connection)
        log_skipped_pairs(connection)
        rate_drivers(connection)
    print(f"Committed. Total load time {time.perf_counter() - total_start:.2f} s")


def copy_table(connection, name, df):
    """Send a DataFrame into an existing table with COPY and print the time it took."""
    start = time.perf_counter()
    columns = ", ".join(df.columns)
    with connection.cursor().copy(f"COPY {name} ({columns}) FROM STDIN WITH (FORMAT csv)") as copy:
        copy.write(df.to_csv(index=False, header=False))
    print(f"  {name:<13} {len(df):>7} rows  {time.perf_counter() - start:6.2f} s")


def rate_drivers(connection):
    """Compute the driver rating from teammate_pairs and store it in driver_rating."""
    print(f"\nDriver rating from {RATING_FROM}:")
    start = time.perf_counter()
    rows = connection.execute(
        "SELECT year, driver_a, driver_b, gap_pct::float8 FROM teammate_pairs WHERE year >= %s",
        (RATING_FROM,),
    ).fetchall()
    pairs = pd.DataFrame(rows, columns=["year", "driver_a", "driver_b", "gap_pct"])
    rating = compute_rating(pairs)
    print(f"  rating computed in {time.perf_counter() - start:.2f} s")
    copy_table(connection, "driver_rating", rating)

    top = connection.execute("""
        SELECT r.rank, d.forename || ' ' || d.surname, r.skill_pct, r.duels
        FROM driver_rating r JOIN drivers d ON d.driver_id = r.driver_id
        WHERE r.rank <= 10 ORDER BY r.rank
    """).fetchall()
    print("\n  Top 10 (skill_pct: % vs the average ranked driver, negative = faster)")
    for rank, name, skill, duels in top:
        print(f"  {rank:>2}. {name:<22} {skill:+.3f}   duels {duels}")


def log_start_effect(connection):
    """Print the headline numbers of the main question, plus Monaco and Spa."""
    races, pole_pct, top3_pct = connection.execute("""
        SELECT count(*),
               round(100.0 * count(*) FILTER (WHERE grid = 1) / count(*), 1),
               round(100.0 * count(*) FILTER (WHERE grid BETWEEN 1 AND 3) / count(*), 1)
        FROM start_finish
        WHERE won
    """).fetchone()
    print("\nStart position effect:")
    print(f"  races {races}, won from pole {pole_pct}%, won from the top 3 {top3_pct}%")

    rows = connection.execute("""
        SELECT c.name, e.races, e.pole_wins, e.top3_wins, e.avg_places_changed
        FROM circuit_start_effect e
        JOIN circuits c ON c.circuit_id = e.circuit_id
        WHERE c.name IN ('Circuit de Monaco', 'Circuit de Spa-Francorchamps')
        ORDER BY c.name
    """).fetchall()
    for name, n, pole, top3, moved in rows:
        print(f"  {name:<29} races {n}, from pole {pole}, from top 3 {top3}, "
              f"avg places changed {moved}")


def log_skipped_pairs(connection):
    """Print how many qualifying team-races were not turned into a teammate pair, and why."""
    team_races, not_two = connection.execute("""
        SELECT count(*), count(*) FILTER (WHERE drivers <> 2)
        FROM (SELECT count(*) AS drivers FROM qualifying GROUP BY race_id, constructor_id) t
    """).fetchone()
    no_session, over_107, kept = connection.execute("""
        SELECT count(*) FILTER (WHERE session IS NULL),
               count(*) FILTER (WHERE session IS NOT NULL AND NOT within_107),
               count(*) FILTER (WHERE session IS NOT NULL AND within_107)
        FROM teammate_pairs_checked
    """).fetchone()
    print("\nQualifying team-races:")
    print(f"  total                       {team_races:>6}")
    print(f"  skipped, not 2 drivers      {not_two:>6}")
    print(f"  skipped, no common session  {no_session:>6}")
    print(f"  skipped, over 107%          {over_107:>6}")
    print(f"  kept in teammate_pairs      {kept:>6}")


def main():
    download()
    extract()
    inspect()
    coverage()
    tables = clean()
    load(tables)


if __name__ == "__main__":
    main()
