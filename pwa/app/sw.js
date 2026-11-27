// Service worker: guarda la aplicación para que abra sin red. La API nunca se guarda en caché.
const VERSION = 'frutika-app-v6';
const ARCHIVOS = ['./', './index.html', './app.js', './db.js', './sync.js', './reglas.js', './estilos.css',
  './manifest.json', './icon-192.png', './icon-512.png'];
self.addEventListener('install', e => { e.waitUntil(caches.open(VERSION).then(c => c.addAll(ARCHIVOS))); self.skipWaiting(); });
self.addEventListener('activate', e => {
  e.waitUntil(caches.keys().then(ks => Promise.all(ks.filter(k => k !== VERSION).map(k => caches.delete(k)))).then(() => self.clients.claim()));
});
self.addEventListener('fetch', e => {
  const url = new URL(e.request.url);
  if (e.request.method !== 'GET' || url.pathname.startsWith('/api/')) return;
  // Primero la copia local; en segundo plano se actualiza si hay red.
  e.respondWith(caches.open(VERSION).then(async c => {
    const local = await c.match(e.request, { ignoreSearch: true });
    const red = fetch(e.request).then(r => { if (r.ok) c.put(e.request, r.clone()); return r; }).catch(() => null);
    return local || (await red) || new Response('Sin conexión', { status: 503 });
  }));
});
