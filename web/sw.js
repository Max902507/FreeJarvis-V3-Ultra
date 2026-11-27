/* Project FreeJarvis · © Max Kröner · Lizenz: PolyForm Noncommercial 1.0.0 (siehe LICENSE) */
/* Project FreeJarvis · Service Worker (macht Jarvis auf dem Handy installierbar).
   Absichtlich sparsam: Er speichert NUR die Offline-Seite und ihr Aussehen. Antworten der Schnittstelle (/api/…),
   Gespräche und Einstellungen landen nie im Zwischenspeicher – sie gehören auf den PC, nicht ins Handy.
   Ist der PC nicht erreichbar (aus, anderes WLAN), zeigt die App die Offline-Seite statt einer Fehlermeldung. */
"use strict";
const SPEICHER = "jarvis-offline-1";
const OFFLINE = ["/offline.html", "/kern/design.css", "/symbole/jarvis-192.png"];

self.addEventListener("install", (e) => {
  e.waitUntil(caches.open(SPEICHER).then((c) => c.addAll(OFFLINE)).then(() => self.skipWaiting()));
});

self.addEventListener("activate", (e) => {
  e.waitUntil(caches.keys().then((namen) => Promise.all(namen.filter((n) => n !== SPEICHER).map((n) => caches.delete(n))))
    .then(() => self.clients.claim()));
});

self.addEventListener("fetch", (e) => {
  const r = e.request;
  if (r.method !== "GET" || new URL(r.url).origin !== self.location.origin) return;
  if (r.mode === "navigate") {
    // Seiten immer frisch vom PC; nur wenn er nicht antwortet, die Offline-Seite.
    e.respondWith(fetch(r).catch(() => caches.match("/offline.html")));
    return;
  }
  if (OFFLINE.includes(new URL(r.url).pathname)) {
    e.respondWith(fetch(r).catch(() => caches.match(r)));
  }
  // alles andere (auch /api/…): normal übers Netz, nichts wird gespeichert
});
