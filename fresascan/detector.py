"""
detector.py - Inferencia de YOLOv8n / YOLO11n exportado a ONNX, sin Ultralytics ni PyTorch.

Salida esperada del modelo (export por defecto de Ultralytics, sin NMS incluido):
    tensor (1, 4 + num_clases, N)  ->  N = 8400 para imgsz=640, 3549 para imgsz=416
    filas 0-3: cx, cy, w, h en píxeles de la imagen de entrada (640x640)
    filas 4..: puntaje por clase (ya pasado por sigmoide)
"""
import ast
import json
import os
import unicodedata

import cv2
import numpy as np
import onnxruntime as ort

COLOR_CAJA = (40, 40, 230)      # BGR: rojo
COLOR_TEXTO = (255, 255, 255)


class DetectorYOLO:
    def __init__(self, ruta_modelo, conf=0.35, iou=0.45, hilos=None, clases=None):
        if not os.path.exists(ruta_modelo):
            raise FileNotFoundError(f"No existe el modelo: {ruta_modelo}")
        opciones = ort.SessionOptions()
        opciones.graph_optimization_level = ort.GraphOptimizationLevel.ORT_ENABLE_ALL
        opciones.intra_op_num_threads = hilos or os.cpu_count() or 4
        self.sesion = ort.InferenceSession(ruta_modelo, sess_options=opciones,
                                           providers=["CPUExecutionProvider"])
        entrada = self.sesion.get_inputs()[0]
        self.nombre_entrada = entrada.name
        alto = entrada.shape[2]
        self.tam = alto if isinstance(alto, int) else 640
        self.conf = conf
        self.iou = iou
        self.clases = clases or self._leer_clases(ruta_modelo)

    def _leer_clases(self, ruta_modelo):
        """1) metadatos que escribe Ultralytics en el .onnx; 2) clases.json junto al modelo."""
        meta = self.sesion.get_modelmeta().custom_metadata_map
        if "names" in meta:
            nombres = ast.literal_eval(meta["names"])          # "{0: 'Angular Leafspot'}"
            return [nombres[i] for i in sorted(nombres)]
        ruta_json = os.path.join(os.path.dirname(ruta_modelo), "clases.json")
        if os.path.exists(ruta_json):
            with open(ruta_json, encoding="utf-8") as f:
                return json.load(f)
        return ["mancha_angular"]

    def _letterbox(self, img):
        """Redimensiona manteniendo proporción y rellena con gris (114), igual que en el entrenamiento."""
        h, w = img.shape[:2]
        r = min(self.tam / h, self.tam / w)
        nh, nw = int(round(h * r)), int(round(w * r))
        redim = cv2.resize(img, (nw, nh), interpolation=cv2.INTER_LINEAR)
        lienzo = np.full((self.tam, self.tam, 3), 114, dtype=np.uint8)
        dy, dx = (self.tam - nh) // 2, (self.tam - nw) // 2
        lienzo[dy:dy + nh, dx:dx + nw] = redim
        return lienzo, r, dx, dy

    def detectar(self, img_bgr):
        """Devuelve una lista de dicts: {clase, confianza (0-1), caja: [x1, y1, x2, y2]} en píxeles de img_bgr."""
        h, w = img_bgr.shape[:2]
        lienzo, r, dx, dy = self._letterbox(img_bgr)
        blob = cv2.cvtColor(lienzo, cv2.COLOR_BGR2RGB).astype(np.float32) / 255.0
        blob = np.transpose(blob, (2, 0, 1))[np.newaxis]          # (1, 3, tam, tam)

        salida = self.sesion.run(None, {self.nombre_entrada: blob})[0]
        pred = np.squeeze(salida, axis=0).T                        # (N, 4 + nc)

        puntajes = pred[:, 4:]
        ids = np.argmax(puntajes, axis=1)
        confs = puntajes[np.arange(len(ids)), ids]
        mascara = confs >= self.conf
        pred, ids, confs = pred[mascara], ids[mascara], confs[mascara]
        if len(confs) == 0:
            return []

        # cx,cy,w,h (espacio letterbox) -> x,y,w,h (espacio de la imagen original)
        cx, cy, bw, bh = pred[:, 0], pred[:, 1], pred[:, 2], pred[:, 3]
        x = (cx - bw / 2 - dx) / r
        y = (cy - bh / 2 - dy) / r
        cajas = np.stack([x, y, bw / r, bh / r], axis=1)

        indices = cv2.dnn.NMSBoxes(cajas.tolist(), confs.tolist(), self.conf, self.iou)
        indices = np.array(indices).flatten()

        detecciones = []
        for i in indices:
            bx, by, bw_i, bh_i = cajas[i]
            x1, y1 = max(0, int(bx)), max(0, int(by))
            x2, y2 = min(w - 1, int(bx + bw_i)), min(h - 1, int(by + bh_i))
            clase_id = int(ids[i])
            nombre = self.clases[clase_id] if clase_id < len(self.clases) else str(clase_id)
            detecciones.append({"clase": nombre, "confianza": float(confs[i]),
                                "caja": [x1, y1, x2, y2]})
        detecciones.sort(key=lambda d: d["confianza"], reverse=True)
        return detecciones

    @staticmethod
    def dibujar(img_bgr, detecciones):
        """Dibuja recuadros y etiquetas sobre una copia de la imagen."""
        salida = img_bgr.copy()
        grosor = max(2, round(min(salida.shape[:2]) / 300))
        escala = max(0.5, min(salida.shape[:2]) / 1000)
        for d in detecciones:
            x1, y1, x2, y2 = d["caja"]
            cv2.rectangle(salida, (x1, y1), (x2, y2), COLOR_CAJA, grosor)
            # Las fuentes de OpenCV no tienen tildes: "Oídio" -> "Oidio"
            clase = unicodedata.normalize("NFKD", d["clase"]).encode("ascii", "ignore").decode()
            texto = f"{clase} {d['confianza'] * 100:.0f}%"
            (tw, th), base = cv2.getTextSize(texto, cv2.FONT_HERSHEY_SIMPLEX, escala, 1)
            y_txt = y1 - 6 if y1 - th - 10 > 0 else y1 + th + 10
            cv2.rectangle(salida, (x1, y_txt - th - 6), (x1 + tw + 8, y_txt + base - 2), COLOR_CAJA, -1)
            cv2.putText(salida, texto, (x1 + 4, y_txt - 2), cv2.FONT_HERSHEY_SIMPLEX,
                        escala, COLOR_TEXTO, 1, cv2.LINE_AA)
        return salida

    def calentar(self, veces=2):
        """La primera inferencia es lenta (reserva de memoria). Se hace al arrancar, no frente al público."""
        dummy = np.full((self.tam, self.tam, 3), 114, dtype=np.uint8)
        for _ in range(veces):
            self.detectar(dummy)
