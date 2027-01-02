// Around the Clock: Einstellungen, Spielstand und Ergebnis, eingehängt über registerGame
(() => {
  // Vorgabe zuerst
  const CHOICES = {
    field: [
      "Feld",
      { double: "Double", single: "Single", inner: "nur inneres Single",
        outer: "nur äußeres Single", triple: "Triple" },
    ],
    mode: [
      "Modus",
      { until_hit: "bis getroffen", one_dart: "1 Dart", three_darts: "3 Darts",
        need_1: "3 Darts bis 1 Treffer", need_2: "3 Darts bis 2 Treffer", need_3: "3 Darts bis 3 Treffer" },
    ],
    order: [
      "Reihenfolge",
      { up: "1 bis 20", down: "20 bis 1", clockwise: "im Uhrzeigersinn",
        counterclockwise: "gegen den Uhrzeigersinn", random: "Zufall" },
    ],
    random: ["Zufall", { redraw: "laufend neu ziehen", shuffle: "einmal je Spiel mischen" }],
  };

  const value = (key) => $(`atc-${key}`).value;

  function choice(key) {
    const [title, options] = CHOICES[key];
    const label = element("label", `${title} `);
    const select = document.createElement("select");
    select.id = `atc-${key}`;
    select.autocomplete = "off";
    select.append(...Object.entries(options).map(([id, text]) => new Option(text, id)));
    label.append(select);
    return label;
  }

  function settings() {
    const labels = Object.keys(CHOICES).map(choice);
    const [field, , order, random] = labels;
    const bullLabel = element("label", "");
    const bull = document.createElement("input");
    bull.type = "checkbox";
    bull.id = "atc-bull";
    bull.checked = true;
    bullLabel.append(bull, " mit Bull");
    random.hidden = true;
    order.addEventListener("change", (event) => {
      random.hidden = event.target.value !== "random";
    });
    // Triple hat kein Bull
    field.addEventListener("change", (event) => {
      bull.disabled = event.target.value === "triple";
    });
    return [...labels, bullLabel];
  }

  function card(player, thrower) {
    const node = element("li", "", player.name === thrower ? "thrower" : "");
    node.append(
      element("div", player.name, "name"),
      element("div", player.target ?? "-", "rest"),
      element("div", player.next.length ? `danach ${player.next.join(" ")}` : "", "next"),
      element("div", `offen ${player.open}`),
      element("div", `Treffer ${player.hits}/${player.darts}`),
      element("div", `Legs ${player.legs}`),
    );
    return node;
  }

  function showScore(game, score, hints) {
    const players = element("ul", "");
    players.id = "players";
    players.append(...game.players.map((player) => card(player, game.thrower)));
    score.replaceChildren(players);
    const parts = ["Around the Clock", CHOICES.field[1][game.field], CHOICES.mode[1][game.mode]];
    hints.replaceChildren(element("span", parts.join(", ")));
  }

  function rate(hits, darts) {
    return darts ? `${hits}/${darts} (${Math.round((hits / darts) * 100)} %)` : "-";
  }

  function table(id, titles, rows) {
    const node = element("table", "");
    node.id = id;
    const head = node.createTHead().insertRow();
    head.append(...titles.map((title) => element("th", title)));
    const body = node.createTBody();
    for (const cells of rows) {
      const row = body.insertRow();
      row.style.cursor = "auto";
      row.append(...cells.map((text) => element("td", text)));
    }
    return node;
  }

  function showResult({ ranked, players }) {
    const total = table(
      "statistics",
      [...(ranked ? ["Platz"] : []), "Spieler", "Darts", "Trefferquote"],
      players.map((player, i) => [
        ...(ranked ? [i + 1] : []),
        player.name,
        player.darts,
        rate(player.hits, player.darts),
      ]),
    );
    // Alle Spieler haben dieselben Ziele
    const targets = table(
      "target-rates",
      ["Ziel", ...players.map((player) => player.name)],
      players[0].targets.map(({ target }, i) => [
        target,
        ...players.map((player) => rate(player.targets[i].hits, player.targets[i].darts)),
      ]),
    );
    return [total, targets];
  }

  registerGame("around_the_clock", {
    label: "Around the Clock",
    settings,
    options: () => ({
      field: value("field"),
      mode: value("mode"),
      order: value("order"),
      random: value("random"),
      bull: $("atc-bull").checked,
    }),
    // Ohne "seed": die Revanche zieht neu
    rematch: ({ field, mode, order, random, bull }) => ({ field, mode, order, random, bull }),
    showScore,
    message: (game) => (game.finish ? "Finish" : ""),
    showResult,
  });
})();
