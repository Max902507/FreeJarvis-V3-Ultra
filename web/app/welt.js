/* Project FreeJarvis · © Max Kröner · Lizenz: PolyForm Noncommercial 1.0.0 (siehe LICENSE) */
/* Project FreeJarvis · Weltkarte mit Live-Daten, Nachrichten und Videosuche.
   Daten holt der Jarvis-Server (gesichert über kern.netz); der Browser lädt nur die Kartenkacheln von OpenStreetMap.
   Popups und Listen bekommen nur Text (DOM-Elemente), nie HTML aus Datenfeeds. */
"use strict";
(function () {
  const J = window.Jarvis;
  const $ = (id) => document.getElementById(id);
  let karte = null, werte = {};
  const ebenen = {};

  function popup(titel, zeilen) {
    const box = J.el("div");
    box.appendChild(J.el("strong", {}, titel));
    for (const z of zeilen.filter(Boolean)) box.appendChild(J.el("div", {}, z));
    return box;
  }
  function farbe() { return getComputedStyle(document.documentElement).getPropertyValue("--akzent").trim() || "#36d6ff"; }

  async function ebeneLaden(typ) {
    if (ebenen[typ]) { ebenen[typ].remove(); delete ebenen[typ]; }
    if (!$("e-" + typ).checked) return;
    const mitte = karte.getCenter();
    const r = await J.api("/api/welt/ebene?typ=" + typ + (typ === "flugzeuge" ? "&lat=" + mitte.lat.toFixed(3) + "&lon=" + mitte.lng.toFixed(3) : ""));
    if (!r.ok) { $("satz").textContent = r.fehler || "Fehler"; return; }
    const gruppe = L.layerGroup();
    for (const p of r.punkte) {
      if (typeof p.lat !== "number" || typeof p.lon !== "number") continue;
      let m;
      if (typ === "erdbeben") m = L.circleMarker([p.lat, p.lon], { radius: 2 + (p.wert || 2) * 2, color: "#ff5d6c", weight: 1, fillOpacity: 0.45 });
      else if (typ === "feuer") m = L.circleMarker([p.lat, p.lon], { radius: 6, color: p.art === "vulkan" ? "#ffc65d" : "#ff7a2f", weight: 1, fillOpacity: 0.6 });
      else m = L.circleMarker([p.lat, p.lon], { radius: 4, color: farbe(), weight: 1, fillOpacity: 0.8 });
      m.bindPopup(popup(p.name || typ, [p.info, p.hoehe ? Math.round(p.hoehe * 0.3048) + " m" : "", p.art === "vulkan" ? "Vulkan" : ""]));
      gruppe.addLayer(m);
    }
    gruppe.addTo(karte);
    ebenen[typ] = gruppe;
    $("satz").textContent = r.satz + " (" + r.quelle + ")";
  }

  async function nachrichten(thema) {
    const r = await J.api("/api/welt/nachrichten" + (thema ? "?thema=" + encodeURIComponent(thema) : ""));
    const ul = $("news"); ul.replaceChildren();
    if (!r.ok) { ul.appendChild(J.el("li", {}, r.fehler || "Fehler")); return; }
    for (const a of (r.artikel || []).slice(0, 12)) {
      const li = J.el("li");
      if (/^https?:\/\//i.test(a.link)) li.appendChild(J.el("a", { href: a.link, target: "_blank", rel: "noopener noreferrer" }, a.titel));
      else li.appendChild(J.el("span", {}, a.titel));
      li.appendChild(J.el("small", {}, " · " + a.quelle));
      ul.appendChild(li);
    }
  }

  async function videos(q) {
    const r = await J.api("/api/welt/videos?q=" + encodeURIComponent(q));
    const ul = $("videos"); ul.replaceChildren();
    for (const v of r.videos || []) {
      if (!/^[\w-]{11}$/.test(v.id)) continue;
      const li = J.el("li");
      li.append(J.el("a", { href: "https://www.youtube-nocookie.com/watch?v=" + v.id, target: "_blank", rel: "noopener noreferrer" }, v.titel), J.el("small", {}, " · " + v.kanal));
      ul.appendChild(li);
    }
    if (!ul.children.length) ul.appendChild(J.el("li", {}, r.fehler || "Keine Treffer."));
  }

  document.addEventListener("DOMContentLoaded", async () => {
    const ws = await J.api("/api/einstellungen");
    werte = ws.werte || {};
    J.aussehen(werte);
    karte = L.map("karte", { zoomControl: true, worldCopyJump: true }).setView([30, 10], 3);
    if (werte.strikt_lokal) {
      $("hinweis").textContent = "Strikt lokal: keine Kartenkacheln und keine Live-Daten.";
    } else {
      L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
        maxZoom: 18, referrerPolicy: "strict-origin-when-cross-origin",
        attribution: "© OpenStreetMap-Mitwirkende",
      }).addTo(karte);
    }
    for (const typ of ["erdbeben", "feuer", "flugzeuge"]) $("e-" + typ).addEventListener("change", () => ebeneLaden(typ));
    karte.on("moveend", () => { if ($("e-flugzeuge").checked) ebeneLaden("flugzeuge"); });
    $("news-form").addEventListener("submit", (e) => { e.preventDefault(); nachrichten($("news-thema").value.trim()); });
    $("video-form").addEventListener("submit", (e) => { e.preventDefault(); const q = $("video-q").value.trim(); if (q) videos(q); });
    if (!werte.strikt_lokal && werte.welt_an !== false) { ebeneLaden("erdbeben"); nachrichten(""); }
  });
})();
