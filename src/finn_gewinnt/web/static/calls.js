// Spielt die Ansagen aus dem Zustand ab, was wann gesagt wird, legt der Server fest
const player = new Audio();
let heard = null; // Nummer der letzten Ansage, null vor dem ersten Stand
let server = null;
let listed = new Set(); // Nummern, die noch gelten
let queue = Promise.resolve();

// Echte Aufnahmen der 180, ohne sie spricht die KI-Stimme
const recordings = fetch("api/recordings")
  .then((response) => (response.ok ? response.json() : []))
  .catch(() => []);
const VOICE_KEY = "voice-180";
$("voice").value = localStorage.getItem(VOICE_KEY) ?? "ai";
$("voice").addEventListener("change", () => localStorage.setItem(VOICE_KEY, $("voice").value));

// Gewählt wird je Ansage, die Wahl gilt so auch während des Spiels
async function source(file) {
  if (file === "180.mp3" && $("voice").value === "recording") {
    const clips = await recordings;
    if (clips.length) return `ansagen-echt/${clips[Math.floor(Math.random() * clips.length)]}`;
  }
  return `ansagen/${file}`;
}

function sound(url) {
  return new Promise((done) => {
    // Eine fehlende Datei darf die folgenden nicht aufhalten
    player.onended = player.onerror = done;
    // Angehalten, etwa mit den Medientasten: sonst stünde die Reihe für immer
    player.onpause = () => player.paused && done();
    player.src = url;
    player.play().then(
      () => ($("sound").hidden = true),
      (error) => {
        if (error.name === "NotAllowedError") $("sound").hidden = false;
        done();
      },
    );
  });
}

function speak({ number, file, delay_ms }) {
  const wait = () => new Promise((done) => setTimeout(done, delay_ms));
  queue = queue
    .then(() => listed.has(number) && wait())
    .then(() => listed.has(number) && source(file))
    .then((url) => url && listed.has(number) && sound(url));
}

document.addEventListener("state", ({ detail: { calls, calls_id, calls_last } }) => {
  // Beim Laden keine alten, ein neu gestarteter Server zählt wieder ab 1
  if (heard === null) heard = calls_last;
  else if (calls_id !== server) heard = 0;
  else if (calls_last < heard) return; // überholte Antwort
  server = calls_id;
  listed = new Set(calls.map((call) => call.number));
  calls.filter((call) => call.number > heard).forEach(speak);
  heard = calls_last;
});

// Der Klick erlaubt den Ton, die gesperrte Ansage läuft noch einmal
$("unmute").addEventListener("click", () => {
  $("sound").hidden = true;
  player.play().catch(() => {});
});
