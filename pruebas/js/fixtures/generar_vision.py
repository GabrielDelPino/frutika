"""Genera el fixture de pruebas/js/vision.test.mjs: la salida real del modelo para una foto de bandeja propia y las
detecciones esperadas según el procedimiento del cuaderno (paso 8). Uso: python generar_vision.py <foto.jpg>"""
import json, sys
from pathlib import Path
import numpy as np, onnxruntime as ort
from PIL import Image, ImageOps

APP = Path(__file__).resolve().parents[3] / 'pwa' / 'app'
ficha = json.loads((APP / 'modelo' / 'frutika-det-v1.json').read_text())
TAM, CLASES, P = ficha['entrada']['forma'][2], ficha['clases'], ficha['postproceso']

im = ImageOps.exif_transpose(Image.open(sys.argv[1])).convert('RGB')
W, H = im.size; r = min(TAM / W, TAM / H); nw, nh = round(W * r), round(H * r)
dx, dy = round((TAM - nw) / 2 - 0.1), round((TAM - nh) / 2 - 0.1)
lienzo = Image.new('RGB', (TAM, TAM), (114, 114, 114)); lienzo.paste(im.resize((nw, nh), Image.BILINEAR), (dx, dy))
x = np.ascontiguousarray(np.asarray(lienzo, np.float32).transpose(2, 0, 1)[None] / 255)
s = ort.InferenceSession(str(APP / 'modelo' / 'frutika-det-v1.onnx'), providers=['CPUExecutionProvider'])
y = s.run(None, {s.get_inputs()[0].name: x})[0]

def iou(a, b):
    x0 = np.maximum(a[:, None, 0], b[None, :, 0]); y0 = np.maximum(a[:, None, 1], b[None, :, 1])
    x1 = np.minimum(a[:, None, 2], b[None, :, 2]); y1 = np.minimum(a[:, None, 3], b[None, :, 3])
    inter = np.clip(x1 - x0, 0, None) * np.clip(y1 - y0, 0, None)
    ar = lambda c: (c[:, 2] - c[:, 0]) * (c[:, 3] - c[:, 1])
    return inter / (ar(a)[:, None] + ar(b)[None, :] - inter + 1e-9)

t = y[0].T; sc = t[:, 4:]; c = sc.argmax(1); cf = sc.max(1); sel = cf >= P['conf_min']
t, c, cf = t[sel], c[sel], cf[sel]
xy = np.stack([t[:, 0] - t[:, 2] / 2, t[:, 1] - t[:, 3] / 2, t[:, 0] + t[:, 2] / 2, t[:, 1] + t[:, 3] / 2], 1)
orden = np.argsort(-cf, kind='stable'); quedan = []; por = {}
for i in orden:
    if any(iou(xy[[i]], xy[[j]])[0, 0] >= P['iou_nms'] for j in por.get(c[i], [])): continue
    por.setdefault(c[i], []).append(i); quedan.append(i)
out = np.clip((xy[quedan] - [dx, dy, dx, dy]) / r, 0, [W, H, W, H])
esperado = {'caja': {'r': r, 'dx': dx, 'dy': dy, 'W': W, 'H': H}, 'dims': list(y.shape),
            'dets': [{'x0': float(a), 'y0': float(b), 'x1': float(cc), 'y1': float(d), 'clase': CLASES[int(k)], 'conf': float(f)}
                     for (a, b, cc, d), k, f in zip(out, c[quedan], cf[quedan])]}
dest = Path(__file__).parent
y.astype('<f4').tofile(dest / 'vision_salida.bin')
(dest / 'vision_esperado.json').write_text(json.dumps(esperado))
print(len(esperado['dets']), 'detecciones')
