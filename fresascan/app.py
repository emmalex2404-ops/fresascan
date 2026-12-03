"""
app.py - Servidor Flask de FresaScan.

Desarrollo:   python app.py                     (http://0.0.0.0:5000)
Producción:   waitress-serve --host=0.0.0.0 --port=5000 --threads=4 app:app
"""
import logging
import os
import time
import uuid
from datetime import datetime

import cv2
from flask import Flask, jsonify, render_template, request

from database import contar_analisis, inicializar_db, insertar_analisis, listar_analisis
from detector import DetectorYOLO
from tratamientos import construir_diagnostico, nombre_es

BASE = os.path.dirname(os.path.abspath(__file__))
CARPETA_STATIC = os.path.join(BASE, "static")
CARPETA_SUBIDAS = os.path.join(CARPETA_STATIC, "subidas")
CARPETA_RESULTADOS = os.path.join(CARPETA_STATIC, "resultados")
RUTA_MODELO = os.environ.get("RUTA_MODELO", os.path.join(BASE, "modelos", "mancha_angular.onnx"))
UMBRAL_CONF = float(os.environ.get("UMBRAL_CONF", "0.35"))
LADO_MAXIMO = int(os.environ.get("LADO_MAXIMO", "1280"))       # px; las fotos de celular son de 12 MP+
EXTENSIONES = {".jpg", ".jpeg", ".png", ".webp", ".bmp"}

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("fresascan")

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 20 * 1024 * 1024          # 20 MB por foto

# --- Arranque: todo lo lento se hace aquí, una sola vez, no durante la demo ---
os.makedirs(CARPETA_SUBIDAS, exist_ok=True)
os.makedirs(CARPETA_RESULTADOS, exist_ok=True)
log.info("Base de datos: %s", inicializar_db())
detector = DetectorYOLO(RUTA_MODELO, conf=UMBRAL_CONF)
detector.calentar()
log.info("Modelo listo: %s | clases=%s | entrada=%dpx", RUTA_MODELO, detector.clases, detector.tam)


def limitar_tamano(img, lado_max):
    h, w = img.shape[:2]
    escala = lado_max / max(h, w)
    if escala >= 1:
        return img
    return cv2.resize(img, (int(w * escala), int(h * escala)), interpolation=cv2.INTER_AREA)


def fecha_del_analisis(texto_cliente):
    """La placa puede no tener la hora correcta sin internet; se prefiere la hora del celular."""
    if texto_cliente:
        try:
            return datetime.fromisoformat(texto_cliente[:19]).isoformat(timespec="seconds")
        except ValueError:
            pass
    return datetime.now().isoformat(timespec="seconds")


def error(mensaje, codigo=400):
    return jsonify(ok=False, error=mensaje), codigo


@app.get("/")
def inicio():
    return render_template("index.html")


@app.get("/api/estado")
def estado():
    return jsonify(ok=True,
                   modelo=os.path.basename(RUTA_MODELO),
                   clases=detector.clases,
                   umbral=round(UMBRAL_CONF * 100),
                   total_analisis=contar_analisis(),
                   hora_servidor=datetime.now().isoformat(timespec="seconds"))


@app.post("/api/analizar")
def analizar():
    archivo = request.files.get("imagen")
    if archivo is None or not archivo.filename:
        return error("No se recibió ninguna imagen.")
    extension = os.path.splitext(archivo.filename)[1].lower() or ".jpg"
    if extension not in EXTENSIONES:
        return error(f"Formato {extension} no soportado. Usa JPG o PNG.")

    # 1) Guardar la foto original
    nombre = datetime.now().strftime("%Y%m%d_%H%M%S_") + uuid.uuid4().hex[:6]
    ruta_original = os.path.join(CARPETA_SUBIDAS, nombre + extension)
    archivo.save(ruta_original)

    img = cv2.imread(ruta_original, cv2.IMREAD_COLOR)    # imread respeta la orientación EXIF
    if img is None:
        os.remove(ruta_original)
        return error("No se pudo leer la imagen. Intenta tomar la foto de nuevo.")
    img = limitar_tamano(img, LADO_MAXIMO)

    # 2) Inferencia
    t0 = time.perf_counter()
    detecciones = detector.detectar(img)
    tiempo_ms = int((time.perf_counter() - t0) * 1000)

    # 3) Diagnóstico (con los nombres de clase originales del modelo)
    diag = construir_diagnostico(detecciones, UMBRAL_CONF)
    for d in detecciones:
        d["clase"] = nombre_es(d["clase"])          # etiquetas en español para la imagen y la web

    # 4) Dibujar recuadros, guardar la imagen procesada y registrar en SQLite
    procesada = detector.dibujar(img, detecciones)
    cv2.imwrite(os.path.join(CARPETA_RESULTADOS, nombre + ".jpg"), procesada,
                [cv2.IMWRITE_JPEG_QUALITY, 85])
    timestamp = fecha_del_analisis(request.form.get("fecha_cliente"))
    ruta_rel_resultado = f"resultados/{nombre}.jpg"
    id_analisis = insertar_analisis(
        timestamp=timestamp,
        plaga_detectada=diag["plaga"],
        confianza=diag["confianza"],
        ruta_imagen=ruta_rel_resultado,
        tratamiento_sugerido=diag["tratamiento_texto"],
        ruta_original=f"subidas/{nombre}{extension}",
        num_detecciones=diag["num_detecciones"],
        severidad=diag["severidad"],
        tiempo_inferencia_ms=tiempo_ms,
    )
    log.info("Análisis #%d: %s %.1f%% (%d detecciones, %d ms)", id_analisis, diag["plaga"],
             diag["confianza"], diag["num_detecciones"], tiempo_ms)

    # 5) Respuesta JSON para la interfaz
    return jsonify(ok=True,
                   id=id_analisis,
                   timestamp=timestamp,
                   imagen_url=f"/static/{ruta_rel_resultado}",
                   tiempo_ms=tiempo_ms,
                   diagnostico=diag,
                   detecciones=[{"clase": d["clase"], "confianza": round(d["confianza"] * 100, 1),
                                 "caja": d["caja"]} for d in detecciones])


@app.get("/api/historial")
def historial():
    try:
        limite = max(1, min(int(request.args.get("limite", 20)), 100))
    except ValueError:
        limite = 20
    filas = listar_analisis(limite)
    for f in filas:
        f["imagen_url"] = f"/static/{f['ruta_imagen']}"
    return jsonify(ok=True, items=filas)


@app.errorhandler(413)
def demasiado_grande(_):
    return error("La foto pesa más de 20 MB.", 413)


@app.errorhandler(500)
def error_interno(e):
    log.exception("Error interno: %s", e)
    return error("Error interno del servidor. Revisa el log.", 500)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=False, threaded=True)
