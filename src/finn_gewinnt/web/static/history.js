// Verlauf je Spieler, nutzt views, element, button und decimal aus game.js
(() => {
  // type -> Werte der Spielart als [Bezeichnung, Text], je neuer Spielart ein Eintrag
  const typeValues = {
    x01: (values) => [
      ["Ø", decimal(values.average)],
      ["Höchstes Finish", values.highest_finish ?? "-"],
      ["Doppelquote", percent(values.double_rate)],
    ],
  };
  let request = 0; // nur die Antwort auf die letzte Auswahl zählt

  function percent(rate) {
    return rate === null ? "-" : `${Math.round(rate * 100)} %`;
  }

  function table(titles, rows) {
    const node = document.createElement("table");
    node.createTHead().insertRow().append(...titles.map((title) => element("th", title)));
    node.createTBody().append(
      ...rows.map((cells) => {
        const row = document.createElement("tr");
        row.append(...cells.map((cell) => {
          if (typeof cell !== "object") return element("td", cell);
          const holder = element("td", "");
          holder.append(cell);
          return holder;
        }));
        return row;
      }),
    );
    return node;
  }

  function when(date) {
    if (!date) return "-";
    return new Date(date).toLocaleString("de-DE", { dateStyle: "medium", timeStyle: "short" });
  }

  function section(entry) {
    const values = [
      ["Spiele", entry.games],
      ["Siege", entry.wins],
      ["Siegquote", percent(entry.win_rate)],
      ...(typeValues[entry.type]?.(entry.values) ?? []),
    ];
    const summary = table(values.map(([title]) => title), [values.map(([, value]) => value)]);
    summary.className = "values";
    const games = table(
      ["Datum", "Spieler", "Sieger", ""],
      entry.recent.map((game) => {
        const date = when(game.date);
        const label = `Spiel vom ${date} löschen`;
        return [
          date,
          game.players.join(", "),
          game.winner ?? "-",
          button("Löschen", label, () => remove(game, date)),
        ];
      }),
    );
    games.className = "games";
    const node = element("section", "");
    node.dataset.type = entry.type;
    node.append(element("h3", views[entry.type]?.label ?? entry.type), summary, games);
    return node;
  }

  function failed(error) {
    if (error.refused) $("history-notice").textContent = error.message;
    else lost();
  }

  async function show() {
    const mine = ++request;
    const player = $("history-player").value;
    try {
      const path = `/api/history?player=${encodeURIComponent(player)}`;
      const types = player ? (await api(path)).types : [];
      if (mine !== request) return;
      const empty = element("p", "Noch keine beendeten Spiele.");
      $("history-content").replaceChildren(...(types.length ? types.map(section) : [empty]));
    } catch (error) {
      failed(error);
    }
  }

  // Auswahl neu füllen, der gewählte Spieler bleibt, solange er noch Spiele hat
  async function load() {
    const select = $("history-player");
    try {
      const { players } = await api("/api/history");
      const chosen = players.includes(select.value) ? select.value : players[0];
      select.replaceChildren(...players.map((name) => new Option(name, name)));
      if (chosen) select.value = chosen;
    } catch (error) {
      failed(error);
      return;
    }
    await show();
  }

  async function remove(game, date) {
    const players = game.players.join(", ");
    if (!confirm(`Spiel vom ${date} (${players}) für alle Mitspieler löschen?`)) return;
    $("history-notice").textContent = "";
    try {
      await api(`/api/history/${encodeURIComponent(game.id)}`, null, "DELETE");
    } catch (error) {
      failed(error);
      return;
    }
    await load();
  }

  $("history").addEventListener("toggle", () => {
    $("history-notice").textContent = "";
    if ($("history").open) load();
  });
  $("history-player").addEventListener("change", () => {
    $("history-notice").textContent = "";
    show();
  });
})();
