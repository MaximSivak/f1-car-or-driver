"""Dashboard: one long page, built from blocks. This file only puts the blocks together.

Each block lives in blocks/<name>/ with block.html, block.css and block.js.
Shared styles and SVG shapes live in shared/ and are loaded once, before the blocks.
"""

import base64
import json
from pathlib import Path

import streamlit as st

import data

HERE = Path(__file__).parent

# Season used for the examples on the page (Red Bull won 21 of 22 races that year).
EXAMPLE_YEAR = 2023

# Menu links: (label, id of the block's <section>). Add one line when a block is added.
MENU_LINKS = [
    ("Start", "start"),
    ("Track", "track"),
    ("Team", "team"),
    ("Exceptions", "exceptions"),
]

# Tracks compared in the track block: key of the files in assets/ -> circuit name in the database.
TRACKS = {"monaco": "Circuit de Monaco", "monza": "Autodromo Nazionale di Monza"}

# List of all tracks: only circuits with at least this many races, so one race does not move the % much.
MIN_RACES = 12

# Teams compared in the team block (constructors.name in the database), in this order.
TEAMS = ("Red Bull", "Ferrari")


def read(path):
    return (HERE / path).read_text(encoding="utf-8")


@st.cache_resource
def register(name):
    """Register a block once per server, not on every rerun of this script."""
    folder = f"blocks/{name}"
    return st.components.v2.component(
        name,
        html=read(f"{folder}/block.html"),
        css=read(f"{folder}/block.css"),
        js=read(f"{folder}/block.js"),
        isolate_styles=False,   # our CSS reaches the page, e.g. body.still and the Streamlit fixes
    )


@st.cache_resource
def register_shared():
    """Shared CSS and SVG shapes; mounted once at the top of the page."""
    return st.components.v2.component(
        "shared",
        html=read("shared/sprites.svg"),
        css=read("shared/common.css"),
        isolate_styles=False,
    )


@st.cache_resource
def track_maps():
    """Map images and circuit lines from assets/, read from disk once per server."""
    maps = {}
    for key in TRACKS:
        image = base64.b64encode((HERE / f"assets/map_{key}.webp").read_bytes()).decode()
        maps[key] = {
            "image": f"data:image/webp;base64,{image}",
            "line": json.loads(read(f"assets/line_{key}.json")),
        }
    return maps


@st.cache_resource
def track_outlines():
    """Small circuit shapes from assets/, read from disk once per server: {circuit name: {label, path}}."""
    return {row["circuit"]: row for row in json.loads(read("assets/track_outlines.json"))}


def all_track_rows():
    """Circuits with MIN_RACES or more, highest exact % first; equal % by the name shown.
    A circuit without a shape is shown by its name only, and one line goes to the log."""
    outlines = track_outlines()
    rows = []
    for row in data.all_circuits(MIN_RACES):
        outline = outlines.get(row["name"])
        if outline is None:
            print(f"No outline for circuit: {row['name']}", flush=True)
        rows.append({
            "label": outline["label"] if outline else row["name"],
            "path": outline["path"] if outline else None,
            "races": row["races"],
            "top3_wins": row["top3_wins"],
            "top3_share": row["top3_share"],
            "top3_pct": row["top3_pct"],
            "highlight": row["name"] in TRACKS.values(),   # the two tracks with large maps
        })
    return sorted(rows, key=lambda r: (-r["top3_share"], r["label"]))


def team_rows():
    """The teams of TEAMS in that order, with poles and wins in EXAMPLE_YEAR."""
    by_name = {row["name"]: row for row in data.teams(EXAMPLE_YEAR, TEAMS)}
    return [by_name[name] for name in TEAMS]


def track_rows():
    """One row per track, in the order of TRACKS: numbers from the database plus the map."""
    by_name = {row["name"]: row for row in data.circuits(tuple(TRACKS.values()))}
    maps = track_maps()
    return [{"key": key, **by_name[name], **maps[key]} for key, name in TRACKS.items()]


st.set_page_config(page_title="Before Lights Out", layout="wide")

# Read everything from the database first; if it is not reachable, show the title and a short message.
try:
    numbers = data.key_numbers()
    grid = data.grid_table()
    season = data.season(EXAMPLE_YEAR)
    tracks = track_rows()
    all_tracks = all_track_rows()
    teams = team_rows()
    comebacks = data.comebacks()
    database_ok = True
except data.DatabaseUnavailable:
    database_ok = False

register_shared()(key="shared")
# Links only to blocks that are on the page: without the database, only the title is there.
register("menu")(key="menu", data={"links": MENU_LINKS if database_ok else []})
register("start_lights")(key="start_lights")

if database_ok:
    register("numbers")(key="numbers", data=numbers)
    register("start")(key="start", data={"rows": grid, "season": season})
    register("track")(key="track", data={"tracks": tracks})
    # all_tracks also carries the map source line for the track block above it.
    register("all_tracks")(key="all_tracks", data={
        "tracks": all_tracks, "min_races": MIN_RACES, "first_year": numbers["first_year"],
    })
    register("team")(key="team", data={"teams": teams, "season": season})
    register("exceptions")(key="exceptions", data={**comebacks, "races": numbers["races"]})
else:
    st.html(
        '<div class="in notice"><b>The race data is not available right now.</b> '
        "The database cannot be reached. Please try again in a minute.</div>"
    )
