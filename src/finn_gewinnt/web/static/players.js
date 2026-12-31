// Gespeicherte Spieler, die Aufstellung (`names`) führt game.js
let saved = [];

function choose(name) {
  if (!names.includes(name)) names.push(name);
  showNames();
}

function showSaved() {
  const rows = saved.map((name) => {
    const row = document.createElement("li");
    row.append(
      element("span", name),
      button("Auswählen", `${name} auswählen`, () => choose(name), names.includes(name)),
      button("Entfernen", `${name} entfernen`, () => forget(name)),
    );
    return row;
  });
  $("saved").replaceChildren(...rows);
}

// Liefert den Fehler, ohne Fehler nichts
async function changePlayers(path, body, method) {
  try {
    saved = await api(path, body, method);
    $("setup-notice").textContent = "";
    showSaved();
  } catch (error) {
    if (error.refused) $("setup-notice").textContent = error.message;
    else lost();
    return error;
  }
}

async function forget(name) {
  const path = `/api/players/${encodeURIComponent(name)}`;
  if (await changePlayers(path, null, "DELETE")) return;
  singleOut.delete(name); // neu angelegt gilt wieder Double Out
  if (names.includes(name)) names.splice(names.indexOf(name), 1);
  showNames();
}

$("setup").addEventListener("toggle", () => {
  if ($("setup").open) changePlayers("/api/players");
});

$("add-player").addEventListener("submit", async (event) => {
  event.preventDefault();
  const name = $("name").value.trim();
  if (!name) return;
  $("name").value = "";
  const error = await changePlayers("/api/players", { name });
  // Lässt sich nur nicht speichern: mitspielen geht trotzdem
  if (!error || error.status >= 500) choose(name);
});
