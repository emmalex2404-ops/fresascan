# entrenar_colab.py - Entrenamiento de YOLOv8n (7 enfermedades de la fresa) y exportación a ONNX.
# Valores del modelo real de FresaScan: yolov8n.pt, 50 épocas, imgsz 640, dataset Roboflow "Strawberry" v2.
# Pensado para Google Colab con GPU (Entorno de ejecución > Cambiar tipo > T4 GPU).
# Ejecuta cada bloque en una celda. Las líneas con "!" son comandos de celda de Colab.

# ---------- Celda 1: dependencias ----------
# !pip install -q ultralytics==8.4.178 roboflow==1.7.1 onnx==1.23.2 onnxslim==0.1.98 onnxruntime==1.31.0

# ---------- Celda 2: descargar el dataset versionado desde Roboflow ----------
# Reemplaza estas líneas por el código de Roboflow: tu versión > Download Dataset > YOLOv8 > Show download code.
from roboflow import Roboflow

rf = Roboflow(api_key="TU_API_KEY")                      # Roboflow > Settings > API Keys
proyecto = rf.workspace("TU_WORKSPACE").project("TU_PROYECTO")    # copia ambos del enlace del dataset en Roboflow
dataset = proyecto.version(1).download("yolov8")          # usa el número de versión que te muestre Roboflow
DATA_YAML = f"{dataset.location}/data.yaml"
print(open(DATA_YAML).read())

# ---------- Celda 3: entrenar ----------
from ultralytics import YOLO

modelo = YOLO("yolov8n.pt")             # el modelo de FresaScan es YOLOv8n
modelo.train(
    data=DATA_YAML,
    epochs=50,                          # FresaScan: 50 épocas
    patience=25,                        # se detiene si no mejora en 25 épocas
    imgsz=640,
    batch=16,
    optimizer="auto",
    cos_lr=True,
    close_mosaic=10,
    degrees=15, fliplr=0.5, flipud=0.2, hsv_v=0.3,   # aumentos extra en línea
    project="runs", name="mancha_angular", exist_ok=True,
)

# ---------- Celda 4: evaluar ----------
mejor = YOLO("runs/mancha_angular/weights/best.pt")
m = mejor.val(data=DATA_YAML, split="test")
print(f"mAP50={m.box.map50:.3f}  mAP50-95={m.box.map:.3f}  precisión={m.box.mp:.3f}  recall={m.box.mr:.3f}")

# ---------- Celda 5: exportar a ONNX (lo que va a la placa) ----------
# imgsz fijo y sin dynamic: ONNX Runtime optimiza mejor un grafo estático en CPU ARM.
ruta_onnx = mejor.export(format="onnx", imgsz=640, opset=12, simplify=True, dynamic=False)
print("Exportado:", ruta_onnx)
# Variante más rápida para la placa (menos precisión en lesiones pequeñas):
# mejor.export(format="onnx", imgsz=416, opset=12, simplify=True, dynamic=False)

# ---------- Celda 6: comprobar el .onnx con ONNX Runtime (igual que en la placa) ----------
import onnxruntime as ort
s = ort.InferenceSession(ruta_onnx, providers=["CPUExecutionProvider"])
print("Entrada:", s.get_inputs()[0].shape, "Salida:", s.get_outputs()[0].shape)
print("Clases:", s.get_modelmeta().custom_metadata_map.get("names"))

# ---------- Celda 7: descargar ----------
# from google.colab import files; files.download(ruta_onnx)
# Renómbralo a mancha_angular.onnx y cópialo a la placa:
#   scp best.onnx arduino@<ip-de-la-placa>:~/fresascan/modelos/mancha_angular.onnx
