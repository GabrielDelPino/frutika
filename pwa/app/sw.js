// Service worker: guarda la aplicación para que abra sin red. La API nunca se guarda en caché.
const VERSION = 'frutika-app-v20';
const ARCHIVOS = ['./', './index.html', './app.js', './db.js', './sync.js', './reglas.js', './vision.js', './vision.worker.js',
  './estilos.css', './manifest.json', './icon-192.png', './icon-512.png'];
// Modelo de madurez y ONNX Runtime Web (spec 005, unos 27 MB). Se guardan aparte: si el dispositivo no tiene espacio,
// la aplicación igual queda instalada y el registro manual funciona (RF-005-08).
const VISION = ['./modelo/frutika-det-v1.json', './modelo/frutika-det-v1.onnx', './vendor/ort/ort.wasm.min.mjs',
  './vendor/ort/ort-wasm-simd-threaded.mjs', './vendor/ort/ort-wasm-simd-threaded.wasm'];
// Archivos que no cambian dentro de una versión: se sirven desde la copia local sin volver a descargarlos.
const FIJOS = /\/(modelo|vendor)\//;

self.addEventListener('install', e => {
  e.waitUntil(caches.open(VERSION).then(async c => {
    await c.addAll(ARCHIVOS);
    await c.addAll(VISION).catch(() => {});
  }));
  self.skipWaiting();
});
self.addEventListener('activate', e => {
  e.waitUntil(caches.keys().then(ks => Promise.all(ks.filter(k => k !== VERSION).map(k => caches.delete(k)))).then(() => self.clients.claim()));
});
self.addEventListener('fetch', e => {
  const url = new URL(e.request.url);
  if (e.request.method !== 'GET' || url.pathname.startsWith('/api/')) return;
  if (FIJOS.test(url.pathname)) {
    e.respondWith(caches.open(VERSION).then(async c => {
      const local = await c.match(e.request, { ignoreSearch: true });
      if (local) return local;
      const r = await fetch(e.request);
      if (r.ok) c.put(e.request, r.clone());
      return r;
    }));
    return;
  }
  // Primero la copia local; en segundo plano se actualiza si hay red.
  e.respondWith(caches.open(VERSION).then(async c => {
    const local = await c.match(e.request, { ignoreSearch: true });
    const red = fetch(e.request).then(r => { if (r.ok) c.put(e.request, r.clone()); return r; }).catch(() => null);
    return local || (await red) || new Response('Sin conexión', { status: 503 });
  }));
});
