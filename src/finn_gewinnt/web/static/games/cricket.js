// Cricket: Einstellungen, Spielstand und Ergebnis, eingehängt über registerGame aus game.js
(() => {
  const VARIANTS = { cricket: "Cricket", tactics: "Tac Tics", random: "Random Cricket" };
  const SCORINGS = { standard: "Standard", cut_throat: "Cut Throat", no_score: "No Score" };
  const MARKS = ["", "/", "X", "(X)"];
  const BULL = 25;

  function choice(text, id, choices) {
    const label = element("label", `${text} `);
    const select = document.createElement("select");
    select.id = id;
    select.append(...Object.entries(choices).map(([value, name]) => new Option(name, value)));
    label.append(select);
    return label;
  }

  function settings() {
    return [
      choice("Spiel", "cricket-variant", VARIANTS),
      choice("Wertung", "cricket-scoring", SCORINGS),
    ];
  }

  // Zeilen sind die Ziele, Spalten die Spieler
  function showScore(game, score, hints) {
    const table = element("table", "");
    table.id = "cricket";
    table.createCaption().textContent = `${VARIANTS[game.variant]}, ${SCORINGS[game.scoring]}`;
    const row = (section, title, text, name = () => "") => {
      const line = section.insertRow();
      const cells = game.players.map((player) => {
        const thrower = player.name === game.thrower ? "thrower" : "";
        return element("td", text(player), `${thrower} ${name(player)}`.trim());
      });
      line.append(element("th", title), ...cells);
      return line;
    };
    row(table.createTHead(), "", (player) => player.name);
    const body = table.createTBody();
    game.targets.forEach((target, i) => {
      const line = row(body, target === BULL ? "Bull" : target, (p) => MARKS[p.marks[i]]);
      // Bei allen zu: das Ziel zählt nicht mehr
      if (game.players.every((player) => player.marks[i] === MARKS.length - 1)) {
        line.className = "dead";
      }
    });
    row(body, "Punkte", (player) => player.points);
    row(body, "MPR", (player) => decimal(player.mpr));
    row(body, "Legs", (player) => player.legs);
    score.replaceChildren(table);
    hints.replaceChildren();
  }

  function statisticsRow(player, place) {
    const cells = [
      ...(place ? [place] : []),
      player.name,
      decimal(player.mpr),
      player.best_turn,
      player.points,
    ];
    const row = document.createElement("tr");
    row.append(...cells.map((text) => element("td", text)));
    return row;
  }

  function showResult({ ranked, players }) {
    const table = element("table", "");
    table.id = "statistics";
    const titles = [...(ranked ? ["Platz"] : []), "Spieler", "MPR", "Beste Aufnahme", "Punkte"];
    const head = table.createTHead().insertRow();
    head.append(...titles.map((title) => element("th", title)));
    const rows = players.map((player, i) => statisticsRow(player, ranked ? i + 1 : null));
    table.createTBody().append(...rows);
    return [table];
  }

  registerGame("cricket", {
    label: "Cricket",
    settings,
    options: () => ({ variant: $("cricket-variant").value, scoring: $("cricket-scoring").value }),
    // Ohne Ziele: Random Cricket zieht neu
    rematch: (game) => ({ variant: game.variant, scoring: game.scoring }),
    showScore,
    message: (game) => (game.leg_winner ? `Leg für ${game.leg_winner}` : ""),
    showResult,
  });
})();
