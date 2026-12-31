const MODE_RETRY_MS = 500;

// Bis unter derselben Adresse ein anderer Modus antwortet, dann neu laden. Mit `server` reicht
// ein anderer Server: nach "Erneut suchen" können die Kameras weiterhin fehlen
async function openNextMode(current, server) {
  try {
    const response = await fetch("api/mode");
    if (response.ok) {
      const restarted = server && response.headers.get("X-Server") !== server;
      if (restarted || (await response.json()).mode !== current) return location.reload();
    }
  } catch {
    // Der Server startet gerade neu
  }
  setTimeout(openNextMode, MODE_RETRY_MS, current, server);
}

async function switchMode(current, server, target) {
  const buttons = document.querySelectorAll("[data-switch]");
  for (const button of buttons) button.disabled = true;
  const response = await fetch("api/mode", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ mode: target }),
  });
  if (response.ok) return openNextMode(current, server);
  const notice = document.getElementById("switch-notice");
  if (notice) notice.textContent = (await response.json()).detail;
  for (const button of buttons) button.disabled = false;
}

// Schalter zeigen, die der laufende Server anbietet (nur unter `start`)
async function showSwitches() {
  const response = await fetch("api/mode");
  const server = response.headers.get("X-Server");
  const { mode, switches } = await response.json();
  for (const button of document.querySelectorAll("[data-switch]")) {
    if (!switches.includes(button.dataset.switch)) continue;
    button.addEventListener("click", () => switchMode(mode, server, button.dataset.switch));
    button.hidden = false;
  }
}

showSwitches();
