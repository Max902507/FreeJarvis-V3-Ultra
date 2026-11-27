/* Project FreeJarvis · © Max Kröner · Lizenz: PolyForm Noncommercial 1.0.0 (siehe LICENSE) */
/* Project FreeJarvis · Kern im Browser: Gespräch mit dem eigenen Server.
   Regeln: Text immer per textContent einsetzen, nie als HTML. Keine Inline-Skripte (CSP verbietet sie). */
"use strict";
(function () {
  async function api(pfad, daten) {
    const opt = { method: daten === undefined ? "GET" : "POST", headers: {}, cache: "no-store", credentials: "same-origin" };
    if (daten !== undefined) {
      opt.headers["Content-Type"] = "application/json";
      opt.headers["X-Jarvis"] = "1";
      opt.body = JSON.stringify(daten);
    }
    let r;
    try { r = await fetch(pfad, opt); }
    catch (e) { return { ok: false, fehler: "Jarvis ist nicht erreichbar. Läuft das schwarze Fenster noch?", _status: 0 }; }
    let j = {};
    try { j = await r.json(); } catch (e) { j = { ok: false, fehler: "Antwort nicht lesbar" }; }
    if (!r.ok && j.ok === undefined) j.ok = false;
    j._status = r.status;
    return j;
  }

  function el(tag, attrs, text) {
    const e = document.createElement(tag);
    for (const [k, v] of Object.entries(attrs || {})) {
      if (k === "class") e.className = v; else if (v !== false && v !== null && v !== undefined) e.setAttribute(k, v === true ? "" : String(v));
    }
    if (text !== undefined) e.textContent = String(text);
    return e;
  }

  function akzent(farbe) {
    if (/^#[0-9a-f]{6}$/i.test(farbe || "")) document.documentElement.style.setProperty("--akzent", farbe);
  }

  // Eigenes Symbolset (web/symbole/icons.svg) statt Emojis: überall gleich, färbt sich mit der Schrift.
  const NS = "http://www.w3.org/2000/svg";
  function icon(name, klasse) {
    const s = document.createElementNS(NS, "svg");
    s.setAttribute("class", "ic" + (klasse ? " " + klasse : "")); s.setAttribute("aria-hidden", "true"); s.setAttribute("focusable", "false");
    const u = document.createElementNS(NS, "use");
    u.setAttribute("href", "/symbole/icons.svg#" + String(name).replace(/[^a-z0-9-]/g, ""));
    s.appendChild(u);
    return s;
  }
  // Knopf/Element mit Symbol und Text
  function mitIcon(tag, attrs, name, text) {
    const e = el(tag, attrs);
    e.appendChild(icon(name));
    if (text !== undefined && text !== "") e.appendChild(el("span", {}, text));
    return e;
  }

  window.Jarvis = { api, el, akzent, icon, mitIcon };
})();
