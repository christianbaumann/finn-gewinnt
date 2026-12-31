// Nur die installierte App nennt ihre Version, sonst bleibt die Seite unverändert
async function showVersion() {
  const response = await fetch("api/version");
  const { version, update } = await response.json();
  if (!version) return;
  const footer = document.getElementById("version");
  footer.textContent = `Version ${version}`;
  if (update) {
    const link = document.createElement("a");
    link.href = update.url;
    link.target = "_blank"; // das Spiel bleibt offen
    link.textContent = `Neue Version ${update.version} herunterladen`;
    footer.append(" · ", link);
  }
  footer.hidden = false;
}

showVersion();
