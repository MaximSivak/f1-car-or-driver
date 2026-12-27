// Monaco against Spa. Numbers come from the database through data (see data.circuits):
//   data.tracks [{key, races, top3_wins, top3_pct, places_changed, image, line}, ...]
// image (map background) and line (circuit as [x, y] points in metres) are read from assets/ by app.py.
// Only words, lap length and the place to pass are written here. No animation in this block.
// Safe to run again: the halves are replaced, not added.

// Both maps show the same window of 1480 x 2320 m, so they have the same scale.
const VIEW = "760 90 1480 2320";

const FLAGS = {
  monaco: '<path d="M0 0h38v19H0z" fill="#ce1126"/><path d="M0 19h38v19H0z" fill="#fff"/>',
  spa: '<path d="M0 0h13v38H0z" fill="#1a1a1a"/><path d="M13 0h12v38H13z" fill="#fdda24"/><path d="M25 0h13v38H25z" fill="#ef3340"/>',
};

// pass: first and last point of the line drawn in yellow.
// label: [point, first line, second line, shift x, shift y] in metres from that point.
const TEXT = {
  monaco: {
    name: "Monaco", style: "m", lap: "3.3 km",
    about: "Narrow city streets. Passing is hard.",
    pass: [43, 54], label: [49, "The one spot", "to try a pass", 30, 190],
  },
  spa: {
    name: "Spa", style: "s", lap: "7.0 km",
    about: "Long straights. In 2023 Verstappen started sixth here and still won.",
    pass: [23, 30], label: [27, "Long straight,", "easy to pass", -450, 215],
  },
};

const path = (points) => "M" + points.map((p) => p.join(" ")).join("L");

function map(track, text) {
  const line = track.line;
  const lap = path(line) + "Z";
  const [at, first, second, dx, dy] = text.label;
  const x = line[at][0] + dx, y = line[at][1] + dy;
  return `<svg class="map" viewBox="${VIEW}" role="img" aria-label="Map of ${text.name} with the circuit, one lap ${text.lap}">` +
    `<image href="${track.image}" width="3000" height="2500"/>` +
    `<path class="o" d="${lap}"/><path class="t" d="${lap}"/>` +
    `<path class="ps" d="${path(line.slice(text.pass[0], text.pass[1] + 1))}"/>` +
    `<text x="${x}" y="${y}">${first}<tspan x="${x}" dy="76">${second}</tspan></text>` +
    // Scale bar: 500 m
    `<path class="sb" d="M790 2350V2390H1290V2350"/><text x="790" y="2315">500 m</text></svg>`;
}

export default function ({ data, parentElement }) {
  parentElement.querySelector(".duo").innerHTML = data.tracks.map((track) => {
    const text = TEXT[track.key];
    return `<div class="tk ${text.style}"><div>` +
      `<h3><svg class="fl" viewBox="0 0 38 38" role="img" aria-label="${text.name} flag">${FLAGS[track.key]}</svg>${text.name}</h3>` +
      `<p class="big">${track.top3_pct}%</p>` +
      `<p>of races won from the top three on the grid</p>` +
      `<p class="about">${text.about}</p>` +
      `<dl><div><dt>One lap</dt><dd>${text.lap}</dd></div>` +
      `<div><dt>Won from the top three</dt><dd>${track.top3_wins} of ${track.races}</dd></div>` +
      `<div><dt>Places gained or lost</dt><dd>${track.places_changed.toFixed(2)}</dd></div></dl>` +
      `</div><div class="mw">${map(track, text)}</div></div>`;
  }).join("");
}
