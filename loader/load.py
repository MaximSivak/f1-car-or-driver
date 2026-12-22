"""Loader, part 1: download the RaceData archive, unzip it and inspect the tables.

Run from the project root:  python loader/load.py
"""

import os
import zipfile
from pathlib import Path

import pandas as pd
import requests

DATA_URL = "https://github.com/TracingInsights/RaceData/releases/latest/download/data.zip"
RAW_DIR = Path("data/raw")
ZIP_PATH = RAW_DIR / "data.zip"

TABLES = [
    "drivers", "constructors", "circuits", "races", "results",
    "qualifying", "lap_times", "pit_stops", "status",
]

SEASON_FROM = int(os.getenv("SEASON_FROM", "1994"))
SEASON_TO = int(os.getenv("SEASON_TO", "2024"))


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
    """Read one CSV; '\\N' marks a missing value in the Ergast format."""
    return pd.read_csv(RAW_DIR / f"{name}.csv", na_values="\\N")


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


def main():
    download()
    extract()
    inspect()
    coverage()


if __name__ == "__main__":
    main()
