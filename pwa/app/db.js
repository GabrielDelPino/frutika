// Almacenamiento local (IndexedDB). Una inspección y su foto se guardan en la misma transacción:
// o quedan ambas o ninguna (guardado atómico).
const NOMBRE = 'frutika', VERSION = 2;
let conexion = null;

export function abrir() {
  if (conexion) return Promise.resolve(conexion);
  return new Promise((ok, mal) => {
    const r = indexedDB.open(NOMBRE, VERSION);
    r.onupgradeneeded = (e) => {
      const db = r.result;
      if (e.oldVersion < 1) {
        db.createObjectStore('config');
        const i = db.createObjectStore('inspecciones', { keyPath: 'id' });
        i.createIndex('estado', 'estado');
        const f = db.createObjectStore('fotos', { keyPath: 'id' });
        f.createIndex('inspeccion_id', 'inspeccion_id');
        f.createIndex('estado', 'estado');
      }
      if (e.oldVersion < 2) {   // recepción de lotes (rol Recepcionista); las tablets con la versión 1 conservan sus datos
        const rc = db.createObjectStore('recepciones', { keyPath: 'id' });
        rc.createIndex('estado', 'estado');
      }
    };
    r.onsuccess = () => { conexion = r.result; ok(conexion); };
    r.onerror = () => mal(r.error);
  });
}

function hecho(t) {
  return new Promise((ok, mal) => { t.oncomplete = () => ok(); t.onerror = () => mal(t.error); t.onabort = () => mal(t.error || new Error('Transacción abortada')); });
}
function pedir(req) { return new Promise((ok, mal) => { req.onsuccess = () => ok(req.result); req.onerror = () => mal(req.error); }); }

export async function leerConfig(clave) {
  const db = await abrir();
  return pedir(db.transaction('config').objectStore('config').get(clave));
}
export async function guardarConfig(clave, valor) {
  const db = await abrir();
  const t = db.transaction('config', 'readwrite');
  t.objectStore('config').put(valor, clave);
  return hecho(t);
}

export async function guardarInspeccion(insp, foto) {
  const db = await abrir();
  const t = db.transaction(['inspecciones', 'fotos'], 'readwrite');
  t.objectStore('inspecciones').put(insp);
  if (foto) t.objectStore('fotos').put(foto);
  await hecho(t);
}

export async function actualizarInspeccion(id, cambios) {
  const db = await abrir();
  const t = db.transaction('inspecciones', 'readwrite');
  const s = t.objectStore('inspecciones');
  const actual = await pedir(s.get(id));
  if (actual) s.put({ ...actual, ...cambios });
  await hecho(t);
}

export async function inspeccion(id) {
  const db = await abrir();
  return pedir(db.transaction('inspecciones').objectStore('inspecciones').get(id));
}
export async function inspecciones() {
  const db = await abrir();
  const todas = await pedir(db.transaction('inspecciones').objectStore('inspecciones').getAll());
  return todas.sort((a, b) => (b.registrada_en || '').localeCompare(a.registrada_en || ''));
}
export async function porEstado(estado) {
  const db = await abrir();
  return pedir(db.transaction('inspecciones').objectStore('inspecciones').index('estado').getAll(estado));
}
export async function fotosPendientes() {
  const db = await abrir();
  return pedir(db.transaction('fotos').objectStore('fotos').index('estado').getAll('pendiente'));
}
export async function fotosDe(inspeccionId) {
  const db = await abrir();
  return pedir(db.transaction('fotos').objectStore('fotos').index('inspeccion_id').getAll(inspeccionId));
}
export async function marcarFoto(id, estado) {
  const db = await abrir();
  const t = db.transaction('fotos', 'readwrite');
  const s = t.objectStore('fotos');
  const f = await pedir(s.get(id));
  if (f) s.put({ ...f, estado });
  await hecho(t);
}
export async function guardarRecepcion(rec) {
  const db = await abrir();
  const t = db.transaction('recepciones', 'readwrite');
  t.objectStore('recepciones').put(rec);
  await hecho(t);
}
export async function actualizarRecepcion(id, cambios) {
  const db = await abrir();
  const t = db.transaction('recepciones', 'readwrite');
  const s = t.objectStore('recepciones');
  const actual = await pedir(s.get(id));
  if (actual) s.put({ ...actual, ...cambios });
  await hecho(t);
}
export async function recepciones() {
  const db = await abrir();
  const todas = await pedir(db.transaction('recepciones').objectStore('recepciones').getAll());
  return todas.sort((a, b) => (b.recibida_en || '').localeCompare(a.recibida_en || ''));
}
export async function recepcionesPorEstado(estado) {
  const db = await abrir();
  return pedir(db.transaction('recepciones').objectStore('recepciones').index('estado').getAll(estado));
}
export async function borrarTodo() {
  const db = await abrir();
  const t = db.transaction(['inspecciones', 'fotos', 'config', 'recepciones'], 'readwrite');
  ['inspecciones', 'fotos', 'config', 'recepciones'].forEach(s => t.objectStore(s).clear());
  await hecho(t);
}
