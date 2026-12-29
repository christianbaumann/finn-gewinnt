const RETRY_MS = 500;
const $ = (id) => document.getElementById(id);

function picture(source, caption) {
  const figure = document.createElement("figure");
  const image = document.createElement("img");
  image.src = source;
  image.alt = caption;
  const text = document.createElement("figcaption");
  text.textContent = caption;
  figure.append(image, text);
  return figure;
}

async function start() {
  const { reference, current } = await (await fetch("api/cameras")).json();
  reference.forEach((name, i) => {
    const row = document.createElement("div");
    row.className = "row";
    const chosen = picture(`api/current/${current[i]}.jpg`, `Aktuelles Bild für ${name}`);
    const select = document.createElement("select");
    select.dataset.camera = name;
    current.forEach((key, n) => select.add(new Option(`Bild ${n + 1}`, key)));
    select.value = current[i];
    select.addEventListener("change", () => {
      chosen.querySelector("img").src = `api/current/${select.value}.jpg`;
    });
    chosen.append(select);
    row.append(picture(`api/reference/${name}.jpg`, `Kalibrierbild ${name}`), chosen);
    $("rows").append(row);
  });
}

// Bis die Live-Anzeige unter derselben Adresse antwortet
async function openLive() {
  try {
    if ((await fetch("api/state")).ok) return location.reload();
  } catch {
    // Der Server startet gerade neu
  }
  setTimeout(openLive, RETRY_MS);
}

async function assign() {
  const selects = [...document.querySelectorAll("select")];
  const cameras = Object.fromEntries(selects.map((s) => [s.dataset.camera, s.value]));
  const response = await fetch("api/assign", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ cameras }),
  });
  if (!response.ok) {
    $("message").textContent = (await response.json()).detail;
    return;
  }
  $("assign").disabled = true;
  openLive();
}

$("assign").addEventListener("click", assign);
start();
