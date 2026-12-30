// Two team cards for one season. Numbers come from the database through data:
//   data.teams  [{name, poles, wins}, ...] (see data.teams)
//   data.season {year, races, pole_wins}   (see data.season)
// Year, number of races, poles and wins come from the database. Written by hand, and checked
// against the database only for 2023 (if EXAMPLE_YEAR in app.py changes, write them again):
//   - Red Bull: Verstappen started ninth in Miami and won.
//   - Ferrari: "seven races from first place", "Red Bull won six of them".
//   - Note under the cards: "In one race Mercedes started first and did not win."
// "30 km/h more speed" is NOT from our database: it comes from Sky Sports,
// "Explained: why Red Bull's RB19 is dominating F1 2023" (link in section 9 of the design brief).
// Safe to run again: the cards are replaced, not added.

const STYLE = {
  "Red Bull": {
    colour: "#2b4c9f",
    text: "Very hard to hold off on the straights. In Miami Verstappen started ninth, passed rivals with 30 km/h more speed and won.",
  },
  "Ferrari": {
    colour: "#b30900",
    text: "Quick too: it started seven races from first place. Red Bull won six of them.",
  },
};

export default function ({ data, parentElement }) {
  const { year, races } = data.season;
  const redBull = data.teams.find((t) => t.name === "Red Bull");

  // One square per race of the season; the first n are white.
  const squares = (n) => `<div class="seg" style="--k:${races}">` +
    Array.from({ length: races }, (_, i) => `<i class="${i < n ? "y" : ""}"></i>`).join("") + `</div>`;
  const row = (label, n) => `<div class="row"><span>${label}</span>${squares(n)}<span class="num">${n}</span></div>`;

  parentElement.querySelector(".lead").textContent =
    `In ${year} Red Bull won ${redBull.wins} of the ${races} races, even when another team started first.`;
  parentElement.querySelector(".tm").innerHTML = data.teams.map((t) => {
    const style = STYLE[t.name];
    return `<div class="tc" style="--tc:${style.colour}"><h3>${t.name}</h3><p>${style.text}</p>` +
      row("Started first", t.poles) + row("Won the race", t.wins) + `</div>`;
  }).join("");
  parentElement.querySelector(".tag").textContent =
    `Each bar shows all ${races} races of ${year}. In one race Mercedes started first and did not win.`;
}
