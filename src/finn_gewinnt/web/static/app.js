const CAMERA_COUNT = 3;
const WIRES = ["20 und 1", "6 und 10", "3 und 19", "11 und 14"];

// Aus der Live-Anzeige heraus, mit ?camera= nur für eine Kamera
const EMBEDDED = location.pathname.startsWith("/kalibrierung");
const ONLY = new URLSearchParams(location.search).get("camera");

const $ = (id) => document.getElementById(id);
const canvas = $("view");
const context = canvas.getContext("2d");
// je Kamera: Bild, ungefähre Klickpunkte, Klicks, Feldgrenzen, zuletzt geprüfter Punkt
let cameras = {};
let current = null;

function say(text, isError = false) {
  $("message").textContent = text;
  $("message").className = isError ? "error" : "";
}

async function api(path, body) {
  const options = body && {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  };
  const response = await fetch(path, options);
  const data = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(data.detail ?? "Anfrage fehlgeschlagen.");
  return data;
}

async function listCameras() {
  let found = await api("api/cameras");
  if (ONLY) {
    found = found.filter((c) => c.name === ONLY);
    document.querySelector("h1").textContent = `Neukalibrierung ${ONLY}`;
    for (const step of document.querySelectorAll("[data-all]")) step.remove();
  }
  const suggested = found.filter((c) => c.suggested);
  const names = ONLY ? [ONLY] : Array.from({ length: CAMERA_COUNT }, (_, i) => `cam${i + 1}`);
  for (const [slot, name] of names.entries()) {
    const label = document.createElement("label");
    label.textContent = name;
    const select = document.createElement("select");
    for (const camera of found) {
      select.add(new Option(`${camera.name} [${camera.id}]`, camera.id));
    }
    const preferred = found.find((c) => c.name === name) ?? suggested[slot];
    if (preferred) select.value = preferred.id;
    const preview = document.createElement("img");
    preview.alt = `Vorschau ${name}`;
    const show = () => (preview.src = `api/preview.jpg?id=${encodeURIComponent(select.value)}`);
    select.addEventListener("change", show);
    preview.addEventListener("error", async () => {
      const data = await fetch(preview.src).then((r) => r.json()).catch(() => ({}));
      say(`Keine Vorschau für ${name}. ${data.detail ?? ""}`, true);
    });
    label.append(select, preview);
    $("slots").append(label);
    show();
  }
}

function prompt() {
  const camera = cameras[current];
  if (camera.outlines) {
    say("Grenzen prüfen. Ein Klick ins Bild zeigt Feld und Punkte.");
  } else {
    const n = camera.clicks.length;
    say(`Klick ${n + 1} von ${WIRES.length}: äußerer Rand des Triple-Rings ` +
        `am Draht zwischen ${WIRES[n]}.`);
  }
}

function marker([x, y], text) {
  context.beginPath();
  context.arc(x, y, 6, 0, 2 * Math.PI);
  context.stroke();
  context.fillText(text, x + 10, y - 6);
}

// Absichtlich große Markierung, die ungefähre Stelle genügt
function hint([x, y], number, isNext) {
  context.save();
  context.strokeStyle = context.fillStyle = isNext ? "#f0f" : "#fff";
  context.lineWidth = isNext ? 8 : 3;
  context.beginPath();
  context.arc(x, y, 45, 0, 2 * Math.PI);
  context.stroke();
  context.font = "bold 48px system-ui";
  context.fillText(number, x + 50, y - 35);
  if (isNext) {
    // Pfeil von oben, am oberen Bildrand von unten
    const side = y > 180 ? -1 : 1;
    context.beginPath();
    context.moveTo(x, y + side * 170);
    context.lineTo(x, y + side * 60);
    context.moveTo(x - 25, y + side * 90);
    context.lineTo(x, y + side * 55);
    context.lineTo(x + 25, y + side * 90);
    context.stroke();
  }
  context.restore();
}

function draw() {
  const camera = cameras[current];
  context.drawImage(camera.image, 0, 0);
  context.font = "22px system-ui";
  context.lineWidth = 1;
  context.strokeStyle = context.fillStyle = "#ff0";
  if (camera.outlines) {
    for (const line of camera.outlines.lines) {
      context.beginPath();
      line.forEach(([x, y]) => context.lineTo(x, y));
      context.stroke();
    }
    context.textAlign = "center";
    for (const { text, position } of camera.outlines.labels) {
      context.fillText(text, ...position);
    }
    context.textAlign = "start";
  }
  if (!camera.outlines) {
    camera.hints.forEach((point, i) => {
      if (i >= camera.clicks.length) hint(point, i + 1, i === camera.clicks.length);
    });
  }
  context.strokeStyle = context.fillStyle = "#f0f";
  context.lineWidth = 2;
  if (!camera.outlines) camera.clicks.forEach((point, i) => marker(point, i + 1));
  if (camera.probe) marker(camera.probe.point, camera.probe.text);
}

function select(name) {
  current = name;
  for (const button of $("tabs").children) {
    button.setAttribute("aria-pressed", button.dataset.camera === name);
    button.textContent = button.dataset.camera + (cameras[button.dataset.camera].outlines ? " ✓" : "");
  }
  $("save").disabled = !Object.values(cameras).every((c) => c.outlines);
  draw();
  prompt();
}

function reset() {
  Object.assign(cameras[current], { clicks: [], outlines: null, probe: null });
  select(current);
}

// Während der Anpassung darf sich das Bild nicht ändern
function setBusy(busy) {
  $("capture").disabled = $("reset").disabled = busy;
}

async function capture() {
  say("Nehme auf ...");
  const ids = [...document.querySelectorAll("#slots select")].map((s) => s.value);
  const { cameras: names, hints } = await api("api/capture", { ids });
  cameras = {};
  $("tabs").replaceChildren();
  for (const name of names) {
    const image = new Image();
    image.src = `api/frames/${name}.jpg?t=${Date.now()}`;
    await image.decode();
    cameras[name] = { image, hints: hints[name] ?? [], clicks: [], outlines: null, probe: null };
    const button = document.createElement("button");
    button.dataset.camera = name;
    button.addEventListener("click", () => select(name));
    $("tabs").append(button);
  }
  $("calibration").hidden = false;
  select(names[0]);
}

async function click(event) {
  const box = canvas.getBoundingClientRect();
  const point = [
    ((event.clientX - box.left) * canvas.width) / box.width,
    ((event.clientY - box.top) * canvas.height) / box.height,
  ];
  const name = current;
  const camera = cameras[name];
  if (camera.outlines) {
    const score = await api(`api/score/${name}`, { point });
    camera.probe = { point, text: score.label };
    draw();
    say(`${score.label}: ${score.points} Punkte`);
    return;
  }
  if (camera.clicks.length >= WIRES.length) return;
  camera.clicks.push(point);
  draw();
  if (camera.clicks.length < WIRES.length) {
    prompt();
    return;
  }
  say("Passe an die Drähte an ...");
  setBusy(true);
  try {
    camera.outlines = await api(`api/calibrate/${name}`, { points: camera.clicks });
  } catch (error) {
    camera.clicks = [];
    if (name === current) draw();
    say(error.message, true);
    return;
  } finally {
    setBusy(false);
  }
  select(current);
}

async function save() {
  const { folder, continues } = await api("api/save", {});
  if (EMBEDDED) return location.assign("../");
  say(`Gespeichert in ${folder}.`);
  if (!continues) return;
  say(`Gespeichert in ${folder}. Die Spielseite folgt ...`);
  $("save").disabled = true;
  openNextMode("calibration");
}

const guard = (action) => (event) => action(event).catch((e) => say(e.message, true));

$("capture").addEventListener("click", guard(capture));
canvas.addEventListener("click", guard(click));
$("reset").addEventListener("click", reset);
$("save").addEventListener("click", guard(save));
$("embedded").hidden = !EMBEDDED;
guard(listCameras)();
