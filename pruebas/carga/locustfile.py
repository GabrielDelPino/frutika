"""Prueba de carga de Frutika (PR-12): 3 tablets sincronizando y 10 usuarios del panel a la vez.
Uso: locust -f pruebas/carga/locustfile.py --headless -u 13 -r 2 -t 10m --host http://127.0.0.1:8000 --csv pruebas/evidencias/carga/rep1
La mezcla es más exigente que el uso real: cada tablet envía 50 registros cada 20 a 40 s
(un turno real son unas 60 muestras), y una de cada cuatro veces reenvía el lote anterior."""
import itertools
import os
import random
import re
import uuid
from datetime import datetime, timezone
from locust import HttpUser, between, task

CLAVE = 'frutika2026'


class Tablet(HttpUser):
    fixed_count = 3
    wait_time = between(20, 40)
    usuarios = itertools.cycle(['operario1', 'operario2', 'supervisor'])

    def on_start(self):
        u = next(Tablet.usuarios)
        r = self.client.post('/api/token/', json={'username': u, 'password': CLAVE}, name='API ingreso')
        self.client.headers['Authorization'] = 'Token ' + r.json()['token']
        self.cat = self.client.get('/api/catalogo/', name='API catálogo').json()
        self.disp = 'carga-' + uuid.uuid4().hex[:4]
        self.anterior = None
        self.n = 0

    def registro(self):
        v = random.choice(self.cat['variedades'])
        self.n += 1
        return {'id': str(uuid.uuid4()), 'registrada_en': datetime.now(timezone.utc).isoformat(),
                'lote': {'codigo': f'C{self.disp[-4:]}{v["nombre"][:2].upper()}{self.n // 20}', 'variedad_id': v['id'],
                         'productor': 'Productor carga', 'csg': '80001'},
                'valores': {'mercado_id': random.choice(self.cat['mercados'])['id'], 'muestra_g': 1000,
                            'temperatura_c': round(random.uniform(8, 21), 1), 'brix': round(random.uniform(9.5, 14), 1),
                            'firmeza': round(random.uniform(55, 90), 1), 'peso_fruto_g': round(random.uniform(1.6, 2.8), 2),
                            'calibre_mm': random.choice([11, 12, 13, 14, 15]), 'bloom_pct': random.choice([70, 85, 95]),
                            'observaciones': ''},
                'defectos': [{'tipo_defecto_id': d['id'], 'gramos': random.choice([0, 5, 10, 20])}
                             for d in random.sample(self.cat['defectos'], 4)], 'campos_ts': {}}

    @task
    def sincronizar(self):
        if self.anterior and random.random() < 0.25:
            lote, nombre = self.anterior, 'API sync reenvío 50'
        else:
            lote, nombre = [self.registro() for _ in range(50)], 'API sync 50'
        with self.client.post('/api/sync/', json={'dispositivo': self.disp, 'registros': lote}, name=nombre,
                              catch_response=True) as r:
            estados = [x['estado'] for x in r.json().get('resultados', [])] if r.ok else []
            if not r.ok or len(estados) != 50 or 'rechazado' in estados:
                r.failure(f'{r.status_code} {estados[:3]}')
        self.anterior = lote
        self.client.get('/api/catalogo/', name='API catálogo')


class Panel(HttpUser):
    fixed_count = int(os.environ.get("PANEL", 10))
    wait_time = between(3, 8)
    usuarios = itertools.cycle(['supervisor', 'gerente', 'admin'])

    def on_start(self):
        r = self.client.get('/panel/ingresar/', name='Panel ingreso (página)')
        token = re.search(r'name="csrfmiddlewaretoken" value="([^"]+)"', r.text).group(1)
        self.client.post('/panel/ingresar/', data={'username': next(Panel.usuarios), 'password': CLAVE,
                                                    'csrfmiddlewaretoken': token}, name='Panel ingreso')
        self.ids = []

    @task(3)
    def inicio(self):
        self.client.get('/panel/', name='Panel inicio')

    @task(2)
    def lista(self):
        r = self.client.get('/panel/inspecciones/', name='Panel lista (300 filas)')
        self.ids = re.findall(r'/panel/inspecciones/([0-9a-f-]{36})/', r.text)[:50] or self.ids

    @task(2)
    def filtro(self):
        self.client.get(f'/panel/inspecciones/?lote=V{random.randint(0, 1619):05d}', name='Panel filtro por lote')

    @task(2)
    def detalle(self):
        if self.ids:
            self.client.get(f'/panel/inspecciones/{random.choice(self.ids)}/', name='Panel detalle')

    @task(1)
    def trazabilidad(self):
        self.client.get(f'/panel/trazabilidad/?lote=V{random.randint(0, 1619):05d}', name='Panel trazabilidad')

    @task(1)
    def alertas(self):
        self.client.get('/panel/alertas/', name='Panel alertas')
