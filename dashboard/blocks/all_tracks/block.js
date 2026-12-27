// All tracks with at least data.min_races races, already sorted by app.py (highest exact % first).
//   data.tracks [{label, path, races, top3_wins, top3_pct, highlight}, ...] (see data.all_circuits)
// path is the small shape from assets/track_outlines.json; null if there is none, then only the name is shown.
// Safe to run again: the list is replaced, not added.
export default function ({ data, parentElement }) {
  parentElement.querySelector(".lead").textContent =
    `How often the winner started in the top three. All ${data.tracks.length} tracks with at least ${data.min_races} races, from most to least.`;
  parentElement.querySelector(".all").innerHTML = data.tracks.map((t) =>
    `<div class="${t.highlight ? "k" : ""}">` +
    (t.path ? `<svg viewBox="0 0 160 96" aria-hidden="true"><path d="${t.path}"/></svg>` : "") +
    `${t.label}<b>${t.top3_pct}%</b><small>${t.top3_wins} of ${t.races} races</small></div>`
  ).join("");
}
