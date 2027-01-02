// Spielstart und Spielstand, der Stand kommt mit dem Ereignis "state" aus live.js
const names = [];
const views = {}; // type -> Spielart aus games/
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

function decimal(number) {
  return number.toLocaleString("de-DE", { minimumFractionDigits: 1, maximumFractionDigits: 1 });
}

function chosenView() {
  return views[$("game-type").value];
}

// Jede Spielart meldet sich hier an, die erste ist vorgewählt.
// { label, options(players), rematch(game), showScore(game, score, hints), showResult(result, game),
//   optional: settings(), playerOption(name), forget(name), message(game) }
function registerGame(type, view) {
  views[type] = view;
  $("game-type").append(new Option(view.label, type));
  const panel = element("span", "");
  panel.dataset.type = type;
  panel.append(...(view.settings?.() ?? []));
  panel.hidden = $("game-type").value !== type;
  $("game-settings").append(panel);
}

function move(index, step) {
  names.splice(index + step, 0, ...names.splice(index, 1));
  showNames();
}

function showNames() {
  const rows = names.map((name, i) => {
    const row = document.createElement("li");
    const remove = () => {
      names.splice(i, 1);
      showNames();
    };
    const option = chosenView().playerOption?.(name);
    row.append(
      element("span", name),
      ...(option ? [option] : []),
      button("↑", `${name} nach oben`, () => move(i, -1), i === 0),
      button("↓", `${name} nach unten`, () => move(i, 1), i === names.length - 1),
      button("Abwählen", `${name} abwählen`, remove),
    );
    return row;
  });
  $("names").replaceChildren(...rows);
  showSaved(); // players.js
}

function showGame(game) {
  $("setup").hidden = Boolean(game);
  $("scoreboard").hidden = !game;
  if (!game) return;
  const view = views[game.type];
  $("undo").disabled = !game.undoable;
  $("legs").textContent = `Leg ${game.leg}, Gewinn-Legs ${game.legs_to_win}`;
  view.showScore(game, $("score"), $("score-hints"));
  showTiebreak(game.tie);
  $("message").textContent = message(game, view);
}

function message(game, view) {
  if (game.winner) return `${game.winner} gewinnt`;
  return game.tie.length ? "Stechen: Wer hat gewonnen?" : view.message?.(game) ?? "";
}

function showTiebreak(tied) {
  $("tiebreak").hidden = !tied.length;
  $("tiebreak").replaceChildren(
    ...tied.map((name) =>
      button(name, name, (event) => {
        // Der zweite Klick eines Doppelklicks träfe schon das nächste Stechen
        if (event.detail <= 1) change("/api/game/tiebreak", { player: name });
      }),
    ),
  );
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
  // Das Skript der Spielart kann beim ersten Stand noch fehlen
  if (detail.game && !views[detail.game.type]) return;
  // Nur bei Änderungen neu aufbauen
  const content = JSON.stringify(detail.game);
  if (content !== scoreShown) showGame(detail.game);
  scoreShown = content;
});

$("game-type").addEventListener("change", () => {
  for (const panel of $("game-settings").children) {
    panel.hidden = panel.dataset.type !== $("game-type").value;
  }
  showNames();
});
$("new-game").addEventListener("submit", (event) => {
  event.preventDefault();
  changeGame({
    type: $("game-type").value,
    players: names,
    legs_to_win: Number($("legs-to-win").value),
    options: chosenView().options(names),
  });
});
// Ein Doppelklick ginge zwei Aufnahmen zurück und verwürfe die erste
$("undo").addEventListener("click", (event) => {
  if (event.detail <= 1) change("/api/game/undo", {});
});
$("end").addEventListener("click", () => changeGame(null, "DELETE"));
