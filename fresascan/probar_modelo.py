"""
probar_modelo.py - Prueba el .onnx por consola, sin Flask. Úsalo en tu PC y luego en la placa.

    python probar_modelo.py foto_hoja.jpg
    python probar_modelo.py foto_hoja.jpg --modelo modelos/mancha_angular.onnx --conf 0.35 --repeticiones 20
"""
import argparse
import statistics
import time

import cv2

from detector import DetectorYOLO

p = argparse.ArgumentParser()
p.add_argument("imagen")
p.add_argument("--modelo", default="modelos/mancha_angular.onnx")
p.add_argument("--conf", type=float, default=0.35)
p.add_argument("--repeticiones", type=int, default=10)
a = p.parse_args()

t0 = time.perf_counter()
det = DetectorYOLO(a.modelo, conf=a.conf)
print(f"Carga del modelo: {(time.perf_counter() - t0) * 1000:.0f} ms | entrada {det.tam}px | clases {det.clases}")

img = cv2.imread(a.imagen)
if img is None:
    raise SystemExit(f"No se pudo leer {a.imagen}")

det.calentar()
tiempos = []
for _ in range(a.repeticiones):
    t = time.perf_counter()
    detecciones = det.detectar(img)
    tiempos.append((time.perf_counter() - t) * 1000)

print(f"Inferencia: mediana {statistics.median(tiempos):.0f} ms | min {min(tiempos):.0f} | max {max(tiempos):.0f}")
print(f"Detecciones: {len(detecciones)}")
for d in detecciones:
    print(f"  {d['clase']:<20} {d['confianza'] * 100:5.1f}%  caja={d['caja']}")

salida = a.imagen.rsplit(".", 1)[0] + "_resultado.jpg"
cv2.imwrite(salida, det.dibujar(img, detecciones))
print(f"Imagen con recuadros: {salida}")
