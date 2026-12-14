// Ejecuta el detector de madurez con ONNX Runtime Web (WebAssembly, un hilo) fuera del hilo principal (spec 005).
// Los archivos de ONNX Runtime están en vendor/ort/ (copia local, sin CDN) para que funcione sin conexión.
import * as ort from './vendor/ort/ort.wasm.min.mjs';

ort.env.wasm.wasmPaths = new URL('./vendor/ort/', self.location).href;
ort.env.wasm.numThreads = 1;   // varios hilos exigen aislamiento entre orígenes (COOP/COEP); ver plan 005
ort.env.wasm.proxy = false;
let sesion = null;

self.onmessage = async ({ data }) => {
  const { id, tipo } = data;
  try {
    if (tipo === 'cargar') {
      if (!sesion) sesion = await ort.InferenceSession.create(data.modelo, { executionProviders: ['wasm'], graphOptimizationLevel: 'all' });
      self.postMessage({ id, ok: true });
      return;
    }
    if (!sesion) throw new Error('El modelo no está cargado');
    const t0 = performance.now();
    const x = new ort.Tensor('float32', data.datos, [1, 3, data.tam, data.tam]);
    const out = await sesion.run({ [sesion.inputNames[0]]: x });
    const y = out[sesion.outputNames[0]];
    const salida = y.data instanceof Float32Array ? y.data : Float32Array.from(y.data);
    self.postMessage({ id, ok: true, salida, dims: y.dims, ms: performance.now() - t0 }, [salida.buffer]);
  } catch (e) {
    self.postMessage({ id, ok: false, error: String(e?.message || e) });
  }
};
