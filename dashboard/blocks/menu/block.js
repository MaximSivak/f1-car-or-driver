// Menu: links to the blocks on the page and the Pause motion button.
// data.links comes from MENU_LINKS in app.py: [["Start", "start"], ...].
// Safe to run again: everything below replaces what was there, nothing is added twice.
export default function ({ data, parentElement }) {
  const links = parentElement.querySelector(".links");
  links.innerHTML = data.links.map(([label, id]) => `<a href="#${id}">${label}</a>`).join("");

  const button = parentElement.querySelector(".pause");
  const quiet = matchMedia("(prefers-reduced-motion: reduce)");
  const body = document.body;

  // The paused state is the class "still" on <body>; every block reads it from there.
  const setPaused = (paused) => {
    body.classList.toggle("still", paused);
    // CSS animations stop through the class "still". Everything else that is running right now
    // (CSS transitions such as the cars driving off, bars growing in the table) is paused and resumed here.
    document.getAnimations().forEach((a) => {
      if (!(a instanceof CSSAnimation)) paused ? a.pause() : a.play();
    });
    button.innerHTML = (paused ? "Play" : "Pause") + "<span>&nbsp;motion</span>";
    button.setAttribute("aria-pressed", paused);
  };

  // onclick / onchange replace an old handler instead of adding a second one.
  button.onclick = () => setPaused(!body.classList.contains("still"));
  quiet.onchange = () => setPaused(quiet.matches);

  // First run: follow the system "reduce motion" setting. Later runs keep the user's choice.
  if (body.dataset.motionReady) {
    setPaused(body.classList.contains("still"));
  } else {
    body.dataset.motionReady = "yes";
    setPaused(quiet.matches);
  }
}
