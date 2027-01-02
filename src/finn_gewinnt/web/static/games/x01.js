// 501: Einstellungen, Spielstand und Ergebnis, eingehängt über registerGame aus game.js
(() => {
  const singleOut = new Set(); // Namen ohne Double Out, alle anderen spielen mit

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

  function settings() {
    const label = element("label", "");
    const box = document.createElement("input");
    box.type = "checkbox";
    box.id = "play-on";
    label.append(box, " bis alle fertig sind");
    return [label];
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

  // `score` steht über der Meldung, `hints` darunter
  function showScore(game, score, hints) {
    const players = element("ul", "");
    players.id = "players";
    players.append(...game.players.map((player) => card(player, game.thrower)));
    score.replaceChildren(players);
    const checkout = element("span", game.checkout ? `Checkout: ${game.checkout.join(" ")}` : "");
    checkout.id = "checkout";
    const value = game.lead > 0 ? `+${game.lead}` : game.lead;
    const lead = element("span", game.lead === null ? "" : `Rückstand/Vorsprung: ${value}`);
    lead.id = "lead";
    hints.replaceChildren(checkout, lead);
  }

  function statisticsRow(player, place) {
    const rate = player.double_rate;
    const cells = [
      ...(place ? [place] : []),
      player.name,
      decimal(player.average),
      player.leg_averages.map(decimal).join(" / "),
      player.highest_turn,
      player.tons,
      player.high_tons,
      player.maximums,
      player.highest_finish ?? "-",
      rate === null ? "-" : `${Math.round(rate * 100)} %`,
    ];
    const row = document.createElement("tr");
    row.append(...cells.map((text) => element("td", text)));
    return row;
  }

  function showResult({ ranked, players }) {
    const table = element("table", "");
    table.id = "statistics";
    const titles = [
      ...(ranked ? ["Platz"] : []),
      "Spieler", "Ø", "Ø je Leg", "Höchste", "100+", "140+", "180", "Höchstes Finish",
      "Doppelquote",
    ];
    const head = table.createTHead().insertRow();
    head.append(...titles.map((title) => element("th", title)));
    const rows = players.map((player, i) => statisticsRow(player, ranked ? i + 1 : null));
    table.createTBody().append(...rows);
    return [table];
  }

  registerGame("x01", {
    label: "501",
    settings, // Felder im Formular
    playerOption: outRule, // Feld je Spieler
    forget: (name) => singleOut.delete(name), // neu angelegt gilt wieder die Vorgabe
    options: (players) => ({
      play_on: $("play-on").checked,
      single_out: players.filter((name) => singleOut.has(name)),
    }),
    // Einstellungen des beendeten Spiels, Zufall gehört nicht hinein
    rematch: (game) => ({
      play_on: game.play_on,
      single_out: game.players.filter((p) => !p.double_out).map((p) => p.name),
    }),
    showScore,
    message: (game) => (game.bust ? "Überworfen" : game.finish ? "Finish" : ""),
    showResult,
  });
})();
