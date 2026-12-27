// Two team cards for one season. Numbers come from the database through data:
//   data.teams  [{name, poles, wins}, ...] (see data.teams)
//   data.season {year, races, pole_wins}   (see data.season)
// The sentences below were checked against the database for 2023 (Ferrari 7 and 1, Mercedes 1 and 0).
// If EXAMPLE_YEAR in app.py changes, these sentences must be written again.
// Safe to run again: the cards are replaced, not added.

// Own badges (no team logos): short name, colour, colour of the lower stripe.
const STYLE = {
  "Red Bull": { cls: "rb", badge: ["RB", "#101f49", "#e10600"] },
  "Ferrari": { cls: "fe", badge: ["FE", "#e10600", "#7a0300"] },
};

const badge = ([text, colour, stripe]) =>
  `<svg class="bg" viewBox="0 0 44 44" aria-hidden="true"><path d="M10 2H42L34 42H2Z" fill="${colour}" stroke="#fff" stroke-opacity=".5"/>` +
  `<path d="M4.4 30L2 42H34L36.4 30Z" fill="${stripe}"/><text x="22" y="24" text-anchor="middle" fill="#fff" style="font:400 19px Anton">${text}</text></svg>`;

export default function ({ data, parentElement }) {
  const { year, races } = data.season;
  // One square per race of the season; the first n are white.
  const squares = (n) => `<div class="seg">${Array.from({ length: races }, (_, i) => `<i class="${i < n ? "y" : ""}"></i>`).join("")}</div>`;
  const row = (label, n) => `<div class="row"><span>${label}</span>${squares(n)}<span class="num">${n}</span></div>`;

  parentElement.querySelector(".lead").textContent =
    `In ${year} Ferrari started first seven times and won once. A good place on the grid is not enough without a strong team.`;
  parentElement.querySelector(".tm").innerHTML = data.teams.map((t) => {
    const style = STYLE[t.name];
    return `<div class="tc ${style.cls}"><header>${badge(style.badge)}<h3>${t.name}</h3></header>` +
      row("Started first", t.poles) + row("Won", t.wins) + `</div>`;
  }).join("");
  parentElement.querySelector(".tag").textContent =
    `${year} season, ${races} races. In the one race left, Mercedes started first and did not win.`;
}
