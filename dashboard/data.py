"""All database queries of the dashboard. The dashboard only reads.

Connection settings come from environment variables set in docker-compose.yml.
Results are cached for CACHE_SECONDS, so the database is not asked again on every page load.
"""

import os

import psycopg
import streamlit as st
from psycopg.rows import dict_row

CACHE_SECONDS = 600


class DatabaseUnavailable(Exception):
    """The dashboard could not reach PostgreSQL."""


def query(sql, params=None):
    """Run one SELECT and return the rows as a list of dicts."""
    try:
        with psycopg.connect(
            host=os.environ["POSTGRES_HOST"],
            dbname=os.environ["POSTGRES_DB"],
            user=os.environ["POSTGRES_USER"],
            password=os.environ["POSTGRES_PASSWORD"],
            connect_timeout=5,
            row_factory=dict_row,     # rows as {"column": value}
        ) as connection:
            connection.read_only = True   # PostgreSQL refuses any write in this session
            return connection.execute(sql, params).fetchall()
    except psycopg.OperationalError as error:
        # One short line in the log; the full message is not shown to the visitor.
        print(f"Database unavailable: {error.__class__.__name__}", flush=True)
        raise DatabaseUnavailable from None


@st.cache_data(ttl=CACHE_SECONDS)
def key_numbers():
    """Numbers for the four cards. Every race has one winner, so winners = races."""
    numbers = query("""
        SELECT count(*)::int AS races,
               count(DISTINCT year)::int AS seasons,
               min(year) AS first_year,
               max(year) AS last_year,
               round(100.0 * count(*) FILTER (WHERE grid = 1) / count(*))::int AS pole_pct,
               round(100.0 * count(*) FILTER (WHERE grid BETWEEN 1 AND 3) / count(*))::int AS top3_pct
        FROM start_finish
        WHERE won
    """)[0]
    numbers["leader_pct"] = query(
        "SELECT round(leader_win_pct)::int AS pct FROM first_lap_effect"
    )[0]["pct"]
    return numbers


@st.cache_data(ttl=CACHE_SECONDS)
def grid_table():
    """Win and podium % by grid place: 1 to 5 one row each, then 6-10 and 11+ grouped.
    Grouped rows add up wins, podiums and starts first and divide after that."""
    return query("""
        SELECT CASE WHEN grid <= 5 THEN grid WHEN grid <= 10 THEN 6 ELSE 11 END AS from_grid,
               sum(starts)::int AS starts,
               sum(wins)::int AS wins,
               sum(podiums)::int AS podiums,
               round(100.0 * sum(wins) / sum(starts), 1)::float AS win_pct,
               round(100.0 * sum(podiums) / sum(starts), 1)::float AS podium_pct
        FROM grid_chances
        GROUP BY 1
        ORDER BY 1
    """)


@st.cache_data(ttl=CACHE_SECONDS)
def season(year):
    """Races and wins from first place in one season."""
    return query(
        "SELECT year, races::int, pole_wins::int FROM season_start_effect WHERE year = %s",
        (year,),
    )[0]


@st.cache_data(ttl=CACHE_SECONDS)
def circuits(names):
    """Start effect per circuit, for the circuits with these names (as in circuits.name).
    names must be a tuple, so the cache can use it as a key."""
    return query("""
        SELECT c.name,
               e.races::int,
               e.top3_wins::int,
               round(e.top3_win_pct)::int AS top3_pct
        FROM circuit_start_effect e
        JOIN circuits c USING (circuit_id)
        WHERE c.name = ANY(%s)
    """, (list(names),))


@st.cache_data(ttl=CACHE_SECONDS)
def all_circuits(min_races):
    """Every circuit with at least min_races races. top3_share is the exact share, used for sorting;
    top3_pct is rounded from the same counts, for display."""
    return query("""
        SELECT c.name,
               e.races::int,
               e.top3_wins::int,
               (1.0 * e.top3_wins / e.races)::float AS top3_share,
               round(100.0 * e.top3_wins / e.races)::int AS top3_pct
        FROM circuit_start_effect e
        JOIN circuits c USING (circuit_id)
        WHERE e.races >= %s
    """, (min_races,))


@st.cache_data(ttl=CACHE_SECONDS)
def teams(year, names):
    """Times each team started first and won in one season. names must be a tuple (cache key)."""
    return query("""
        SELECT k.name, t.poles::int, t.wins::int
        FROM season_team_effect t
        JOIN constructors k USING (constructor_id)
        WHERE t.year = %s AND k.name = ANY(%s)
    """, (year, list(names)))


@st.cache_data(ttl=CACHE_SECONDS)
def comebacks():
    """Wins from far back (the rule is in the view comeback_wins) and how many of them had a safety car."""
    return query("""
        SELECT count(*)::int AS wins,
               count(*) FILTER (WHERE had_safety_car)::int AS with_safety_car
        FROM comeback_wins
    """)[0]
