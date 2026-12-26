"""Dashboard: one long page, built from blocks. This file only puts the blocks together.

Each block lives in blocks/<name>/ with block.html, block.css and block.js.
Shared styles and SVG shapes live in shared/ and are loaded once, before the blocks.
"""

from pathlib import Path

import streamlit as st

import data

HERE = Path(__file__).parent

# Season used for the examples on the page (Red Bull won 21 of 22 races that year).
EXAMPLE_YEAR = 2023

# Menu links: (label, id of the block's <section>). Add one line when a block is added.
MENU_LINKS = [
    ("Start", "start"),
]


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


st.set_page_config(page_title="Before Lights Out", layout="wide")

# Read everything from the database first; if it is not reachable, show the title and a short message.
try:
    numbers = data.key_numbers()
    grid = data.grid_table()
    season = data.season(EXAMPLE_YEAR)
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
else:
    st.html(
        '<div class="in notice"><b>The race data is not available right now.</b> '
        "The database cannot be reached. Please try again in a minute.</div>"
    )
