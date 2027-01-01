const POLL_MS = 100;
const IMAGE_MS = 500;
const TIMEOUT_MS = 2000;

const $ = (id) => document.getElementById(id);
const svg = $("board");
let markers = null;
let current = null;
let selected = null;
let shown = "";
let busy = false;

async function api(path, body, method = body ? "POST" : "GET") {
  const options = { method, signal: AbortSignal.timeout(TIMEOUT_MS) };
  if (body) {
    Object.assign(options, {
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
  }
  const response = await fetch(path, options);
  if (!response.ok) {
    const detail = (await response.json().catch(() => ({}))).detail;
    const error = new Error(typeof detail === "string" ? detail : `Anfrage ${path} fehlgeschlagen.`);
    error.refused = true;
    error.status = response.status;
    throw error;
  }
  return response.json();
}

function shape(parent, name, attributes, text) {
  const element = document.createElementNS("http://www.w3.org/2000/svg", name);
  for (const [key, value] of Object.entries(attributes)) element.setAttribute(key, value);
  if (text !== undefined) element.textContent = text;
  parent.append(element);
  return element;
}

// Winkel im Uhrzeigersinn ab oben, im SVG zeigt y nach unten
function polar(radius, degrees) {
  const angle = (degrees * Math.PI) / 180;
  return [radius * Math.sin(angle), -radius * Math.cos(angle)];
}

function segment(inner, outer, from, to, fill) {
  const d = `M${polar(outer, from)} A${outer},${outer} 0 0 1 ${polar(outer, to)}` +
            ` L${polar(inner, to)} A${inner},${inner} 0 0 0 ${polar(inner, from)} Z`;
  shape(svg, "path", { d, fill, stroke: "#999" });
}

function drawBoard({ board, sectors, rings }) {
  svg.setAttribute("viewBox", `${-board} ${-board} ${2 * board} ${2 * board}`);
  shape(svg, "circle", { r: board, fill: "#333" });
  const width = 360 / sectors.length;
  const [tripleIn, tripleOut] = rings.triple;
  const [doubleIn, doubleOut] = rings.double;
  sectors.forEach((number, i) => {
    const from = (i - 0.5) * width;
    const to = from + width;
    const [field, ring] = i % 2 ? ["#f4efdc", "#4a8f4a"] : ["#555", "#b5433f"];
    segment(rings.outer_bull, tripleIn, from, to, field);
    segment(tripleIn, tripleOut, from, to, ring);
    segment(tripleOut, doubleIn, from, to, field);
    segment(doubleIn, doubleOut, from, to, ring);
    const [x, y] = polar((doubleOut + board) / 2, i * width);
    shape(svg, "text", { x, y, class: "number" }, number);
  });
  shape(svg, "circle", { r: rings.outer_bull, fill: "#4a8f4a" });
  shape(svg, "circle", { r: rings.bull, fill: "#b5433f" });
  markers = shape(svg, "g", {});
}

function trashIcon() {
  const icon = document.createElementNS("http://www.w3.org/2000/svg", "svg");
  icon.setAttribute("viewBox", "0 0 24 24");
  icon.setAttribute("aria-hidden", "true");
  shape(icon, "path", { d: "M4 7h16M9 7V4h6v3M6 7l1 13h10l1-13M10 11v5M14 11v5" });
  return icon;
}

function removeButton(index) {
  const button = document.createElement("button");
  button.type = "button";
  button.className = "remove";
  button.title = `Treffer #${index + 1} löschen`;
  button.setAttribute("aria-label", button.title);
  button.append(trashIcon());
  button.addEventListener("click", (event) => {
    event.stopPropagation();
    // Nach dem ersten Klick eines Doppelklicks liegt hier schon der nächste Dart
    if (event.detail <= 1) {
      change(`/api/darts/${index}?turn=${current.turn}`, null, "DELETE");
    }
  });
  return button;
}

function showDarts(darts, maxDarts) {
  const rows = [];
  markers.replaceChildren();
  for (let i = 0; i < maxDarts; i++) {
    const dart = darts[i];
    const row = document.createElement("tr");
    const cells = dart
      ? [`#${i + 1}`, dart.field ?? "-", dart.points ?? "-", dart.cameras || "-", dart.confidence]
      : [`#${i + 1}`, "", "", "", ""];
    for (const text of cells) row.insertCell().textContent = text;
    if (dart) {
      row.lastChild.className = dart.confidence.replace(" ", "-");
      if (dart.check) {
        const hint = document.createElement("strong");
        hint.className = "check";
        hint.textContent = "bitte prüfen";
        row.lastChild.append(hint);
      }
      row.addEventListener("click", () => select(i));
      row.classList.toggle("selected", i === selected);
    }
    const action = row.insertCell();
    if (dart) action.append(removeButton(i));
    rows.push(row);
    if (dart?.position) {
      const [x, y] = [dart.position[0], -dart.position[1]];
      const name = i === selected ? "marker selected" : "marker";
      const point = shape(markers, "circle", { cx: x, cy: y, r: 6, class: name });
      const tag = shape(markers, "text", { x: x + 18, y: y - 16, class: "tag" }, `#${i + 1}`);
      for (const mark of [point, tag]) mark.addEventListener("click", (event) => pick(event, i));
    }
  }
  $("darts").replaceChildren(...rows);
}

function connection(problem) {
  $("connection").hidden = !problem;
  $("connection").textContent = problem ?? "";
}

let movedShown = "";

function showMoved(names) {
  if (names.join() === movedShown) return;
  movedShown = names.join();
  const warnings = names.map((name) => {
    const warning = document.createElement("p");
    const link = document.createElement("a");
    link.href = `kalibrierung/?camera=${name}`;
    link.textContent = `${name} neu kalibrieren`;
    warning.append(`${name} ist verrutscht und zählt nicht. Darts ziehen, dann `, link, ".");
    return warning;
  });
  $("moved").replaceChildren(...warnings);
}

let blackShown = "";

function showBlack(names) {
  if (names.join() === blackShown) return;
  blackShown = names.join();
  const warnings = names.map((name) => {
    const warning = document.createElement("p");
    warning.textContent = `${name} liefert nur schwarze Bilder und zählt nicht. `
      + "USB-Kabel neu stecken oder neu starten.";
    return warning;
  });
  $("black").replaceChildren(...warnings);
}

function offerRecalibration(names) {
  const link = (text, query) => {
    const anchor = document.createElement("a");
    anchor.href = `kalibrierung/${query}`;
    anchor.textContent = text;
    return anchor;
  };
  const single = names.map((name) => link(name, `?camera=${name}`));
  $("recalibrate").querySelector("nav").replaceChildren(...single, link("alle", ""));
}

// Neuer Stand vom Server, auch für die anderen Skripte
function receive(state) {
  document.dispatchEvent(new CustomEvent("state", { detail: state }));
  show(state);
}

function show(state) {
  if (current && current.turn !== state.turn) selected = null;
  current = state;
  $("simulation").hidden = !state.simulated;
  $("status").hidden = state.simulated;
  $("confirm").hidden = state.simulated;
  connection(state.error);
  showBlack(state.black);
  showMoved(state.moved);
  // Die Simulation hat keine Kameras
  $("recalibrate").hidden = Boolean(state.simulated);
  $("turn").textContent = `Aufnahme ${state.turn}`;
  $("total").textContent = `Summe: ${state.total}`;
  const count = `${state.darts.length}/${state.max_darts} Darts`;
  $("status").textContent = state.phase === "ruhig" ? count : `${count}, ${state.phase}`;
  // Nur bei Änderungen neu aufbauen, sonst gehen Klicks auf die Zeilen verloren
  const content = JSON.stringify([state.darts, selected]);
  if (content !== shown) showDarts(state.darts, state.max_darts);
  shown = content;
  const full = state.darts.length >= state.max_darts;
  $("hint").textContent = hint(full);
  $("bounce").disabled = selected === null && full;
  $("confirm").disabled = !state.confirmable || state.verified;
  $("confirm").textContent = state.verified ? "Gespeichert" : "Aufnahme bestätigen";
}

function select(index) {
  selected = selected === index ? null : index;
  show(current);
}

// Ein Doppelklick darf nicht zweimal ändern, der Index gilt sonst für den nächsten Dart
// Mit Auswahl setzt ein Klick neben einen anderen Treffer die Korrektur dorthin
function pick(event, index) {
  if (selected !== null && selected !== index) return;
  event.stopPropagation();
  select(index);
}

function hint(full) {
  if (selected !== null) {
    return `#${selected + 1} gewählt: richtige Stelle auf der Scheibe anklicken.`;
  }
  const choose = "Zum Korrigieren den Treffer wählen (Liste oder Punkt auf der Scheibe), "
    + "zum Löschen der Mülleimer.";
  return full ? choose : `${choose} Ein Klick daneben ergänzt einen Dart.`;
}

async function change(path, body, method) {
  if (busy) return;
  busy = true;
  try {
    const state = await api(path, body, method);
    selected = null;
    $("notice").textContent = "";
    receive(state);
  } catch (error) {
    if (error.refused) $("notice").textContent = error.message;
    else lost();
  } finally {
    busy = false;
  }
}

// Ausgewählten Treffer ändern, sonst einen ergänzen
function place(position) {
  if (!current || (selected === null && current.darts.length >= current.max_darts)) return;
  const path = selected === null ? "/api/darts" : `/api/darts/${selected}`;
  change(path, { turn: current.turn, position });
}

function lost() {
  connection("Keine Verbindung zum Programm. Läuft es noch?");
  $("status").textContent = "getrennt";
}

async function poll() {
  try {
    receive(await api("/api/state"));
  } catch {
    lost();
  }
  setTimeout(poll, POLL_MS);
}

// Das nächste Bild erst anfordern, wenn das vorige da ist
function stream(name) {
  const figure = document.createElement("figure");
  const image = document.createElement("img");
  image.alt = `Bild ${name} mit Dartachse`;
  const caption = document.createElement("figcaption");
  caption.textContent = name;
  figure.append(image, caption);
  $("cameras").append(figure);
  const load = () => (image.src = `/api/frames/${name}.jpg?t=${Date.now()}`);
  const later = () => setTimeout(load, IMAGE_MS);
  image.addEventListener("load", later);
  image.addEventListener("error", later);
  load();
}

async function start() {
  let geometry;
  try {
    geometry = await api("/api/board");
  } catch {
    lost();
    setTimeout(start, TIMEOUT_MS);
    return;
  }
  drawBoard(geometry);
  geometry.cameras.forEach(stream);
  offerRecalibration(geometry.cameras);
  poll();
}

svg.addEventListener("click", (event) => {
  const point = new DOMPoint(event.clientX, event.clientY).matrixTransform(
    svg.getScreenCTM().inverse(),
  );
  place([point.x, -point.y]);
});
$("bounce").addEventListener("click", () => place(null));
$("confirm").addEventListener("click", () => change("/api/confirm", { turn: current.turn }));
// Im Spiel zählt jede Aufnahme: ein Doppelklick gäbe auch den Nächsten weiter
$("next").addEventListener("click", (event) => {
  if (event.detail <= 1) change("/api/next", {});
});
start();
