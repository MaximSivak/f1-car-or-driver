// Four key numbers. All numbers come from the database through data (see data.key_numbers);
// only the words are written here. Safe to run again: the cards are replaced, not added.
export default function ({ data, parentElement }) {
  const cards = [
    { title: "Races", number: data.races, text: `${data.seasons} seasons, ${data.first_year} to ${data.last_year}` },
    { title: "Won from first place", number: `${data.pole_pct}%`, text: "almost every second race", red: true },
    { title: "Won from the top three", number: `${data.top3_pct}%`, text: "of all races" },
    { title: "Leader after lap one wins", number: `${data.leader_pct}%`, text: "of races" },
  ];
  parentElement.querySelector(".cards").innerHTML = cards.map((c) =>
    `<div class="card${c.red ? " r" : ""}"><h3>${c.title}</h3><span class="num">${c.number}</span><p>${c.text}</p></div>`
  ).join("");
}
