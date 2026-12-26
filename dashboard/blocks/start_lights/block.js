// Title screen: the five lights come on one by one, go out, the cars drive off, and it repeats.
// One loop of 11 seconds:
//   0-1 s    all lights off, cars on the grid
//   1-6 s    one more light every second
//   6-6.8 s  five lights on
//   6.8 s    lights out, cars drive off (class "go"); at 10 s they are back on the grid
// Safe to run again: the HTML is replaced, not added, and an old animation loop is stopped first.

// Car colours on the grid, two cars per colour.
const LIVERIES = ["#f0f0f2", "#12947d", "#f0f0f2", "#ff8a1e", "#12947d", "#2f5fd0", "#ff8a1e", "#e10600", "#2f5fd0", "#e10600"];

export default function ({ parentElement }) {
  // window.beforeLightsOut keeps things that must survive a second run of this function.
  const shared = (window.beforeLightsOut ??= {});
  shared.stopTitle?.();

  const $ = (s) => parentElement.querySelector(s);
  const $$ = (s) => [...parentElement.querySelectorAll(s)];

  // Zigzag truss of the gantry.
  let truss = "M-20 58";
  for (let x = -20, up = 1; x < 2600; x += 32, up ^= 1) truss += `L${x + 32} ${up ? 26 : 58}`;
  $(".truss").setAttribute("d", truss);

  // Five light boxes, two lamps each (top and bottom row light together).
  $(".lamps").innerHTML = [0, 1, 2, 3, 4].map((i) => {
    const x = 6 + i * 112;
    return `<path d="M${x + 42} 58h16v22h-16z" fill="#4a4a56"/>` +
      `<rect x="${x}" y="78" width="100" height="206" rx="12" fill="#040405"/>` +
      `<path d="M${x + 6} 84h5v194h-5z" fill="#2b2b33"/>` +
      [131, 231].map((y) =>
        `<circle cx="${x + 50}" cy="${y}" r="39" fill="#1c1c22"/>` +
        `<circle class="lamp" data-i="${i}" cx="${x + 50}" cy="${y}" r="34"/>` +
        `<circle class="halo" data-i="${i}" cx="${x + 50}" cy="${y}" r="74"/>` +
        `<path d="M${x + 28} ${y - 11}a26 26 0 0 1 30-16" fill="none" stroke="#fff" stroke-opacity=".3" stroke-width="5" stroke-linecap="round"/>`
      ).join("");
  }).join("");

  // Ten cars, numbered 10 (back) to 1 (front). --n is the car's place from left to right.
  const grid = $(".pg");
  grid.innerHTML = LIVERIES.map((colour, k) =>
    `<i style="--n:${k + 0.35};--bd:${colour};--sh:#00000055;--hi:${colour === "#e10600" ? "#fff" : "#15151b"};--ty:#050506">` +
    `<svg viewBox="0 0 280 104" aria-hidden="true"><use href="#tv"/></svg><b>${10 - k}</b></i>`
  ).join("");

  // With "reduce motion" the loop starts at 5.5 s: five lights on, a calm still picture.
  const quiet = matchMedia("(prefers-reduced-motion: reduce)");
  let clock = quiet.matches ? 5.5 : 0.6;
  let shown = -1;
  let last = performance.now();
  let frame = 0;

  // Show the state that belongs to the current time in the loop.
  const draw = () => {
    const s = clock % 11;
    const lit = s < 1 ? 0 : s < 6 ? Math.floor(s) : s < 6.8 ? 5 : 0;
    const go = s >= 6.8 && s < 10;
    const state = lit + (go ? 10 : 0);
    if (state === shown) return;        // nothing changed since the last frame
    shown = state;
    $$(".lamp, .halo").forEach((l) => l.classList.toggle("on", +l.dataset.i < lit));
    grid.style.setProperty("--g", lit / 5);
    grid.classList.toggle("go", go);
  };

  // Runs every frame. While paused (class "still" on <body>) the clock does not move.
  const tick = (now) => {
    const dt = Math.min(0.05, (now - last) / 1000);
    last = now;
    if (!document.body.classList.contains("still")) {
      clock += dt;
      draw();
    }
    frame = requestAnimationFrame(tick);
  };

  draw();
  frame = requestAnimationFrame(tick);

  // Streamlit calls the returned function when the block is removed.
  shared.stopTitle = () => cancelAnimationFrame(frame);
  return shared.stopTitle;
}
