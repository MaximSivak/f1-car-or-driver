// Starting grid table. Numbers come from the database through data:
//   data.rows   [{from_grid, win_pct, podium_pct, ...}, ...] (see data.grid_table)
//   data.season {year, races, pole_wins}                     (see data.season)
// When the table scrolls into view, the bars grow from zero and the car drives to its place.
// Safe to run again: rows are replaced, and an old scroll observer is stopped first.

const LABELS = { 1: "1st", 2: "2nd", 3: "3rd", 4: "4th", 5: "5th", 6: "6–10", 11: "11+" };
const FULL_BAR = 80;   // a bar of 80% fills the whole lane, so the longest bars are not cut short

export default function ({ data, parentElement }) {
  const shared = (window.beforeLightsOut ??= {});
  shared.stopStart?.();

  const lanes = parentElement.querySelector(".lanes");
  const width = (pct) => `${(100 * pct) / FULL_BAR}%`;

  parentElement.querySelector(".rows").innerHTML = data.rows.map((row, i) =>
    `<div class="lane"><span>${LABELS[row.from_grid]}</span>` +
    `<div class="r"><div class="f" style="--x:${width(row.podium_pct)}"></div>` +
    `<div class="f k" style="--x:${width(row.win_pct)}"></div>` +
    // The white car sits in the middle of the red bar of the first row.
    (i === 0 ? `<div class="c" style="--x:${width(row.win_pct)}"><svg viewBox="0 0 280 104" aria-hidden="true"><use href="#tv"/></svg></div>` : "") +
    `</div><b class="w1">${row.win_pct.toFixed(1)}%</b><b>${row.podium_pct.toFixed(1)}%</b></div>`
  ).join("");

  const s = data.season;
  parentElement.querySelector(".year").innerHTML =
    `<b>${s.year}:</b> ${s.pole_wins} of ${s.races} races were won from first place on the grid.`;

  // Grow the bars once, when at least 35% of the table is visible.
  // Not while paused and not with "reduce motion": then the bars simply stand at their length.
  const quiet = matchMedia("(prefers-reduced-motion: reduce)");
  const observer = new IntersectionObserver((entries) => {
    const seen = entries.some((e) => e.isIntersecting);
    if (!seen || document.body.classList.contains("still")) return;
    observer.disconnect();
    if (quiet.matches) return;
    const motion = { duration: 1500, easing: "cubic-bezier(.2,.8,.2,1)" };
    lanes.querySelectorAll(".f").forEach((bar) => bar.animate([{ width: 0 }, {}], motion));
    lanes.querySelectorAll(".c").forEach((car) => car.animate([{ left: 0 }, {}], motion));
  }, { threshold: 0.35 });
  observer.observe(lanes);

  shared.stopStart = () => observer.disconnect();
  return shared.stopStart;
}
