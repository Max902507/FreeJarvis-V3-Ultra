/* Project FreeJarvis · Beispiel-Plugin · © Max Kröner */
"use strict";
document.addEventListener("DOMContentLoaded", async () => {
  const r = await window.Jarvis.api("/api/plugin/polarlicht/gruss");
  document.getElementById("gruss").textContent = r.ok ? r.gruss + " (" + r.zeit + " Uhr)" : (r.fehler || "Plugin aus?");
});
