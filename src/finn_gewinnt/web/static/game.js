// Spielstart und Spielstand, der Stand kommt mit dem Ereignis "state" aus live.js
const names = [];
const singleOut = new Set(); // Namen ohne Double Out, alle anderen spielen mit
let scoreShown = "";

function element(tag, text, name) {
  const node = document.createElement(tag);
  node.textContent = text;
  if (name) node.className = name;
  return node;
}

function button(text, label, action, disabled = false) {
  const node = element("button", text);
  node.type = "button";
  node.disabled = disabled;
  node.setAttribute("aria-label", label);
  node.addEventListener("click", action);
  return node;
}

function move(index, step) {
  names.splice(index + step, 0, ...names.splice(index, 1));
  showNames();
}

function outRule(name) {
  const label = element("label", "");
  const box = document.createElement("input");
  box.type = "checkbox";
  box.checked = !singleOut.has(name);
  box.addEventListener("change", () => {
    if (box.checked) singleOut.delete(name);
    else singleOut.add(name);
  });
  label.append(box, " Double Out");
  return label;
}

function showNames() {
  const rows = names.map((name, i) => {
    const row = document.createElement("li");
    const remove = () => {
      names.splice(i, 1);
      showNames();
    };
    row.append(
      element("span", name),
      outRule(name),
      button("↑", `${name} nach oben`, () => move(i, -1), i === 0),
      button("↓", `${name} nach unten`, () => move(i, 1), i === names.length - 1),
      button("Abwählen", `${name} abwählen`, remove),
    );
    return row;
  });
  $("names").replaceChildren(...rows);
  showSaved(); // players.js
}

function decimal(number) {
  return number.toLocaleString("de-DE", { minimumFractionDigits: 1, maximumFractionDigits: 1 });
}

function card(player, thrower) {
  const node = element("li", "", player.name === thrower ? "thrower" : "");
  node.append(
    element("div", player.name, "name"),
    element("div", player.rest, "rest"),
    element("div", `Legs ${player.legs}`),
    element("div", player.double_out ? "Double Out" : "Single Out"),
    element("div", `Ø ${decimal(player.average)}`),
    element("div", player.last_turn === null ? "-" : `zuletzt ${player.last_turn}`),
  );
  return node;
}

function message(game) {
  if (game.winner) return `${game.winner} gewinnt`;
  if (game.bust) return "Überworfen";
  return game.finish ? "Finish" : "";
}

function showGame(game) {
  $("setup").hidden = Boolean(game);
  $("scoreboard").hidden = !game;
  if (!game) return;
  $("undo").disabled = !game.undoable;
  $("legs").textContent = `Leg ${game.leg}, Gewinn-Legs ${game.legs_to_win}`;
  $("players").replaceChildren(...game.players.map((player) => card(player, game.thrower)));
  $("message").textContent = message(game);
  $("checkout").textContent = game.checkout ? `Checkout: ${game.checkout.join(" ")}` : "";
  const lead = game.lead > 0 ? `+${game.lead}` : game.lead;
  $("lead").textContent = game.lead === null ? "" : `Rückstand/Vorsprung: ${lead}`;
}

async function changeGame(body, method) {
  try {
    await api("/api/game", body, method);
    $("setup-notice").textContent = "";
  } catch (error) {
    if (error.refused) $("setup-notice").textContent = error.message;
    else lost();
  }
}

document.addEventListener("state", ({ detail }) => {
  $("storage-error").hidden = !detail.storage_error;
  $("storage-error").textContent = detail.storage_error ?? "";
  // Nur bei Änderungen neu aufbauen
  const content = JSON.stringify(detail.game);
  if (content !== scoreShown) showGame(detail.game);
  scoreShown = content;
});

$("new-game").addEventListener("submit", (event) => {
  event.preventDefault();
  const legs = Number($("legs-to-win").value);
  changeGame({
    players: names,
    legs_to_win: legs,
    play_on: $("play-on").checked,
    single_out: names.filter((name) => singleOut.has(name)),
  });
});
// Ein Doppelklick ginge zwei Aufnahmen zurück und verwürfe die erste
$("undo").addEventListener("click", (event) => {
  if (event.detail <= 1) change("/api/game/undo", {});
});
$("end").addEventListener("click", () => changeGame(null, "DELETE"));
