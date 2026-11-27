"""Proxy TCP que agrega un retardo fijo en cada sentido, para simular la red entre los usuarios y Azure Chile Central.
Se usa porque el núcleo de la máquina virtual no trae el módulo netem de tc. Cada bloque de datos se reenvía
RETARDO ms después de recibirlo, sin acumular retardos, por lo que limita la latencia y no el ancho de banda.
Uso: python proxy_latencia.py 8000 127.0.0.1:8001 15"""
import asyncio
import sys
import time

ESCUCHA, DESTINO, RETARDO = int(sys.argv[1]), sys.argv[2], float(sys.argv[3]) / 1000
HOST, PUERTO = DESTINO.split(':')


async def tubo(lector, escritor):
    cola = asyncio.Queue()

    async def enviar():
        while True:
            t, datos = await cola.get()
            if datos is None:
                break
            espera = t + RETARDO - time.monotonic()
            if espera > 0:
                await asyncio.sleep(espera)
            escritor.write(datos)
            await escritor.drain()
        escritor.close()

    tarea = asyncio.create_task(enviar())
    try:
        while datos := await lector.read(65536):
            cola.put_nowait((time.monotonic(), datos))
    except (ConnectionError, OSError):
        pass
    cola.put_nowait((0, None))
    try:
        await tarea
    except (ConnectionError, OSError):
        pass


async def atender(cl_lector, cl_escritor):
    try:
        sv_lector, sv_escritor = await asyncio.open_connection(HOST, int(PUERTO))
    except OSError:
        cl_escritor.close()
        return
    await asyncio.gather(tubo(cl_lector, sv_escritor), tubo(sv_lector, cl_escritor))


async def main():
    servidor = await asyncio.start_server(atender, '127.0.0.1', ESCUCHA, backlog=512)
    async with servidor:
        await servidor.serve_forever()

asyncio.run(main())
