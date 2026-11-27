/* Project FreeJarvis · © Max Kröner · Lizenz: PolyForm Noncommercial 1.0.0 (siehe LICENSE) */
/* Project FreeJarvis · Kopplungsseite (Handy). Erreichbar ohne Gerät, sonst nichts.
   Der Code kommt aus dem QR-Code hinter „#“ – dieser Teil geht nie an den Server. Er wird sofort aus der Adresszeile
   entfernt, damit er nicht im Verlauf stehen bleibt. Der Geräteschlüssel kommt als HttpOnly-Cookie: kein Skript,
   auch dieses nicht, kann ihn lesen. */
"use strict";
(function () {
  const J = window.Jarvis, $ = (id) => document.getElementById(id);

  document.addEventListener("DOMContentLoaded", () => {
    const m = /(?:^|[#&])c=([A-Za-z0-9-]{1,20})/.exec(location.hash || "");
    if (m) {
      $("code").value = m[1].toUpperCase();
      try { history.replaceState(null, "", location.pathname); } catch (e) { /* egal */ }
    }
    $("form").addEventListener("submit", async (e) => {
      e.preventDefault();
      $("los").disabled = true;
      const r = await J.api("/api/geraete/koppeln", { code: $("code").value });
      $("los").disabled = false;
      $("meldung").textContent = r.ok ? "Gekoppelt als „" + r.geraet.name + "“. Willkommen!" : (r.fehler || "Das hat nicht geklappt.");
      $("meldung").className = r.ok ? "gut" : "fehler";
      if (r.ok) { $("form").hidden = true; $("weiter").hidden = false; $("schritt2").hidden = false; $("zertifikat").open = true; $("weiter").focus(); }
    });
    if (m) $("los").focus(); else $("code").focus();
  });
})();
