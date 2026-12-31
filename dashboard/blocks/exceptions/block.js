// Wins from far back on the grid. Numbers come from the database through data:
//   data.wins            wins in the view comeback_wins            (see data.comebacks)
//   data.with_safety_car of these, races that had a safety car     (see data.comebacks)
//   data.races           all races, from data.key_numbers
// "11th place" is written by hand: it is the rule of the view itself (grid >= 11 in sql/views.sql).
// If that rule changes, change this text too.
// Safe to run again: the texts are replaced, not added.
export default function ({ data, parentElement }) {
  parentElement.querySelector(".huge").textContent = `${data.wins} of ${data.races}`;
  parentElement.querySelector(".lead").textContent = `${data.wins} races were won from 11th place or lower.`;
  parentElement.querySelector(".sf b").textContent = `${data.with_safety_car} of these ${data.wins}`;
}
