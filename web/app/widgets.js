/* Project FreeJarvis · © Max Kröner · Lizenz: PolyForm Noncommercial 1.0.0 (siehe LICENSE) */
/* Project FreeJarvis · Widgets der Zentrale: Uhr, Wetter, System, Kosten, Gedächtnis.
   Welche erscheinen, steht in der Einstellung „Widgets“. Alles Text per textContent. */
"use strict";
(function () {
  const J = window.Jarvis;
  let werte = {};

  function kachel(id, titel) {
    const k = J.el("section", { class: "kachel", id: "w-" + id });
    k.appendChild(J.el("h3", {}, titel));
    const inhalt = J.el("div", { class: "inhalt" });
    k.appendChild(inhalt);
    document.getElementById("widgets").appendChild(k);
    return inhalt;
  }
  function balken(prozent) {
    const b = J.el("div", { class: "balken" }), i = J.el("i");
    i.style.width = Math.max(0, Math.min(100, prozent || 0)) + "%";
    b.appendChild(i);
    return b;
  }

  const WIDGETS = {
    uhr(box) {
      const zeit = J.el("div", { class: "gross" }), datum = J.el("small");
      box.append(zeit, datum);
      const tick = () => {
        const d = new Date();
        zeit.textContent = d.toLocaleTimeString("de-DE", { hour: "2-digit", minute: "2-digit" });
        datum.textContent = d.toLocaleDateString("de-DE", { weekday: "long", day: "numeric", month: "long" });
      };
      tick(); setInterval(tick, 10000);
    },
    async wetter(box) {
      const laden = async () => {
        const w = await J.api("/api/wetter");
        box.replaceChildren();
        if (!w.ok || w.fehler) { box.appendChild(J.el("small", {}, w.fehler || "Wetter nicht verfügbar")); return; }
        box.append(J.el("div", { class: "gross" }, w.temp + "°"), J.el("div", {}, w.text + " · " + w.ort),
          J.el("small", {}, (w.tmin != null ? w.tmin + "° bis " + w.tmax + "° · " : "") + "Wind " + w.wind + " km/h"));
      };
      laden(); setInterval(laden, 600000);
    },
    async system(box) {
      const laden = async () => {
        const s = await J.api("/api/system");
        box.replaceChildren();
        if (!s.ok) return;
        for (const [name, wert, text] of [["CPU", s.cpu, s.cpu + " %"], ["Arbeitsspeicher", s.ram, s.ram_belegt + " / " + s.ram_gesamt + " GB"],
          ["Festplatte", s.platte, s.platte_frei + " GB frei"]]) {
          if (wert == null) continue;
          box.append(J.el("small", {}, name + " · " + text), balken(wert));
        }
        if (s.laufzeit) box.appendChild(J.el("small", {}, "läuft seit " + s.laufzeit));
      };
      laden(); setInterval(laden, 15000);
    },
    async kosten(box) {
      const laden = async () => {
        const k = await J.api("/api/kosten");
        box.replaceChildren();
        if (!k.ok) return;
        const eur = (v) => (v || 0).toLocaleString("de-DE", { minimumFractionDigits: 2, maximumFractionDigits: 2 }) + " €";
        box.append(J.el("div", { class: "gross" }, eur(k.monat.eur)), J.el("small", {}, "diesen Monat · heute " + eur(k.heute.eur)));
        if (k.limit) box.append(balken(100 * k.monat.eur / k.limit), J.el("small", {}, "Limit " + eur(k.limit) + (k.gesperrt ? " · erreicht" : "")));
        if (k.rest != null) box.appendChild(J.el("small", {}, " · Guthaben ca. " + eur(k.rest)));
      };
      laden(); setInterval(laden, 60000);
    },
    async gedaechtnis(box) {
      const laden = async () => {
        const g = await J.api("/api/gedaechtnis");
        box.replaceChildren();
        const e = (g.eintraege || []).slice(-4).reverse();
        if (!e.length) { box.appendChild(J.el("small", {}, "Noch nichts gemerkt. Sag „Merk dir …“")); return; }
        const ul = J.el("ul");
        for (const x of e) ul.appendChild(J.el("li", {}, (x.thema ? x.thema + ": " : "") + x.text));
        box.append(ul, J.el("small", {}, (g.eintraege || []).length + " Notizen"));
      };
      laden(); setInterval(laden, 30000);
      window.addEventListener("jarvis-vorlesen-ende", laden);
    },
  };
  const TITEL = { uhr: "Zeit", wetter: "Wetter", system: "System", kosten: "Kosten", gedaechtnis: "Gedächtnis" };

  document.addEventListener("DOMContentLoaded", async () => {
    const ws = await J.api("/api/einstellungen");
    werte = ws.werte || {};
    for (const id of werte.widgets || []) {
      if (!WIDGETS[id] || (id === "wetter" && werte.strikt_lokal)) continue;
      WIDGETS[id](kachel(id, TITEL[id]));
    }
  });
})();
