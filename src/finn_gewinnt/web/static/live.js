const POLL_MS = 100;
const IMAGE_MS = 500;
const TIMEOUT_MS = 2000;

const $ = (id) => document.getElementById(id);
const svg = $("board");
let markers = null;

async function api(path, body) {
  const options = { signal: AbortSignal.timeout(TIMEOUT_MS) };
  if (body) {
    Object.assign(options, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
  }
  const response = await fetch(path, options);
  if (!response.ok) throw new Error(`Anfrage ${path} fehlgeschlagen.`);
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
    if (dart) row.lastChild.className = dart.confidence;
    rows.push(row);
    if (dart?.position) {
      const [x, y] = [dart.position[0], -dart.position[1]];
      shape(markers, "circle", { cx: x, cy: y, r: 6, class: "marker" });
      shape(markers, "text", { x: x + 18, y: y - 16, class: "tag" }, `#${i + 1}`);
    }
  }
  $("darts").replaceChildren(...rows);
}

function connection(problem) {
  $("connection").hidden = !problem;
  $("connection").textContent = problem ?? "";
}

function show(state) {
  connection(state.error);
  $("turn").textContent = `Aufnahme ${state.turn}`;
  $("total").textContent = `Summe: ${state.total}`;
  const count = `${state.darts.length}/${state.max_darts} Darts`;
  $("status").textContent = state.phase === "ruhig" ? count : `${count}, ${state.phase}`;
  showDarts(state.darts, state.max_darts);
}

function lost() {
  connection("Keine Verbindung zum Programm. Läuft 'finn-gewinnt live' noch?");
  $("status").textContent = "getrennt";
}

async function poll() {
  try {
    show(await api("/api/state"));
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
  poll();
}

$("next").addEventListener("click", () => api("/api/next", {}).then(show).catch(lost));
start();
