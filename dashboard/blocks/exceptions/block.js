// Wins from far back on the grid, over a night city. Numbers come from the database through data:
//   data.wins            wins in the view comeback_wins            (see data.comebacks)
//   data.with_safety_car of these, races that had a safety car     (see data.comebacks)
//   data.races           all races, from data.key_numbers
// "11th place" is written by hand: it is the rule of the view itself (grid >= 11 in sql/views.sql).
// If that rule changes, change this text too.
//
// The city: far houses, near houses and the wall are SVG pictures drawn here and set as the
// background of their layer. block.css repeats them and slides them to the left; the car stays in place.
// Safe to run again: texts and pictures are replaced, nothing is added.

const COLOURS = {
  hills: "#26324c",
  far: ["#2b3854", "#24304a", ["#7f90b5", "#a8a692"]],    // front, side, lit windows
  near: ["#151c2b", "#101622", ["#c9bd94", "#7686a8"]],
  wall: ["#7c879d", "#a83b35", "#4c566b"],               // wall, red top line, dark lines
};

// SVG picture as a CSS background.
const uri = (w, h, body) =>
  `url("data:image/svg+xml,${encodeURIComponent(`<svg xmlns="http://www.w3.org/2000/svg" width="${w}" height="${h}">${body}</svg>`)}")`;

// A row of houses across the whole width w: random widths and heights between min and max,
// a darker side, and some lit windows (share lit). random() gives the same city every time.
function houses(random, w, h, min, max, [front, side, windows], lit) {
  let s = "", x = 0;
  while (x < w) {
    const bw = Math.min(w - x, 50 + random() * 70), y = h - (min + random() * (max - min));
    s += `<path d="M${x} ${y}h${bw}V${h}h-${bw}z" fill="${front}"/><path d="M${x + bw * .72} ${y}h${bw * .28}V${h}h-${bw * .28}z" fill="${side}"/>`;
    for (let a = x + 8; a < x + bw - 10; a += 13)
      for (let b = y + 12; b < h - 10; b += 17)
        if (random() < lit) s += `<path d="M${a} ${b}h6v8h-6z" fill="${windows[random() * windows.length | 0]}"/>`;
    x += bw;
  }
  return s;
}

function drawCity(nt) {
  let seed = 7;   // fixed start: the same city on every run
  const random = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
  const [wall, top, line] = COLOURS.wall;

  nt.querySelector(".far").style.backgroundImage = uri(1600, 300,
    `<path d="M0 190C140 120 260 100 420 150S700 90 900 120s300 70 420 40 200 10 280 30V300H0z" fill="${COLOURS.hills}"/>` +
    houses(random, 1600, 300, 30, 130, COLOURS.far, .2));
  nt.querySelector(".near").style.backgroundImage = uri(1600, 300, houses(random, 1600, 300, 50, 190, COLOURS.near, .2));

  let fence = `<path d="M0 34h960v42H0z" fill="${wall}"/><path d="M0 34h960v8H0z" fill="${top}"/>` +
    `<path d="M0 66h960v10H0z" fill="${line}"/><path d="M0 6h960M0 18h960" stroke="${line}" stroke-width="1.5"/>`;
  for (let x = 0; x < 960; x += 80) fence += `<path d="M${x + 2} 0v36" stroke="${line}" stroke-width="2" stroke-opacity=".6"/>`;
  nt.querySelector(".wall").style.backgroundImage = uri(960, 76, fence);
}

export default function ({ data, parentElement }) {
  parentElement.querySelector(".huge").textContent = `${data.wins} of ${data.races}`;
  parentElement.querySelector(".lead").textContent = `${data.wins} races were won from 11th place or lower.`;
  parentElement.querySelector(".sf b").textContent = `${data.with_safety_car} of these ${data.wins}`;
  drawCity(parentElement.querySelector(".nt"));
}
