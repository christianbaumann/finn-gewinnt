const MODE_RETRY_MS = 500;

// Bis unter derselben Adresse ein anderer Modus antwortet, dann neu laden
async function openNextMode(current) {
  try {
    const response = await fetch("api/mode");
    if (response.ok && (await response.json()).mode !== current) return location.reload();
  } catch {
    // Der Server startet gerade neu
  }
  setTimeout(openNextMode, MODE_RETRY_MS, current);
}
