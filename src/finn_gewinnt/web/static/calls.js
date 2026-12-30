// Spielt die Ansagen aus dem Zustand ab, was wann gesagt wird, legt der Server fest
const player = new Audio();
let heard = null; // Nummer der letzten Ansage, null vor dem ersten Stand
let queue = Promise.resolve();

function sound(file) {
  return new Promise((done) => {
    // Eine fehlende Datei darf die folgenden nicht aufhalten
    player.onended = player.onerror = done;
    player.src = `ansagen/${file}`;
    player.play().then(
      () => ($("sound").hidden = true),
      (error) => {
        if (error.name === "NotAllowedError") $("sound").hidden = false;
        done();
      },
    );
  });
}

function speak({ file, delay_ms }) {
  queue = queue
    .then(() => new Promise((done) => setTimeout(done, delay_ms)))
    .then(() => sound(file));
}

document.addEventListener("state", ({ detail: { calls } }) => {
  const newest = calls.at(-1)?.number ?? 0;
  // Beim Laden keine alten, nach einem Neustart zählt der Server wieder ab 1
  if (heard === null) heard = newest;
  else if (newest < heard) heard = 0;
  calls.filter((call) => call.number > heard).forEach(speak);
  heard = newest;
});

// Der Klick erlaubt den Ton, die gesperrte Ansage läuft noch einmal
$("unmute").addEventListener("click", () => {
  $("sound").hidden = true;
  player.play().catch(() => {});
});
