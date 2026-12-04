# FresaScan

Detección de enfermedades en plantas de fresa con una **Arduino UNO Q** y una página web para el celular.

Se toma una foto con el celular y se envía por Wi-Fi a la placa. La placa la analiza con un modelo **YOLOv8n** en formato ONNX, sin internet. La página muestra la enfermedad, la confianza, la foto con recuadros y recomendaciones de manejo. Cada análisis queda guardado en un historial (SQLite).

Proyecto desarrollado en el Tecnológico de Estudios Superiores de Villa Guerrero (TESVG), Estado de México. Las fotos y pruebas se hicieron en los invernaderos escolares.

| Dato | Valor |
| --- | --- |
| Enfermedades que reconoce | 7 (ver tabla abajo) |
| Modelo | YOLOv8n, 50 épocas, imágenes de 640 × 640 px |
| mAP50 en validación | 0.916 |
| Tiempo por foto en la UNO Q | 792 ms (mediana de 10 repeticiones) |
| Internet en la placa | Solo para instalar; el análisis es 100 % local |

> Las recomendaciones de tratamiento son orientativas y no sustituyen a un agrónomo. Todo producto químico debe tener registro COFEPRIS para fresa y usarse según su etiqueta.

## Contenido del repositorio

```
fresascan/                  # Todo esto se copia a la placa
├── app.py                  # Servidor Flask: recibe la foto y coordina
├── detector.py             # Ejecuta el modelo ONNX y dibuja los recuadros
├── tratamientos.py         # Diagnóstico en español y recomendaciones
├── database.py             # Base de datos SQLite (tabla "analisis")
├── probar_modelo.py        # Prueba el modelo desde la terminal, sin la web
├── requirements.txt        # Librerías de Python con versión fija
├── modelos/
│   └── mancha_angular.onnx # Modelo entrenado (7 clases, ~12 MB)
├── templates/
│   └── index.html          # Página web para el celular
└── sistema/
    ├── instalar.sh         # Instalación en la placa
    └── fresascan.service   # Arranque automático (sin probar todavía)
entrenamiento/
└── entrenar_colab.py       # Entrenamiento y exportación a ONNX en Google Colab
```

El modelo se llama `mancha_angular.onnx` porque el proyecto empezó solo con esa enfermedad; hoy reconoce 7.

## Versiones usadas

Son las versiones que se usaron al hacer el proyecto: las más nuevas que había el 16 de octubre de 2026, cuando se instaló la placa.

¿Por qué importa? Los programas se actualizan seguido y una versión nueva a veces hace que algo deje de funcionar. Por eso `requirements.txt` y `entrenar_colab.py` ya dicen qué versión exacta instalar de cada librería, por ejemplo `flask==3.1.3` (el `==` significa "instala exactamente esta versión"). No tienes que hacer nada extra: con los comandos de esta guía se instalan solas las mismas versiones.

| Programa o librería | Versión | Dónde |
| --- | --- | --- |
| Arduino App Lab | 0.10.0 | Computadora |
| Debian Linux | 13 "trixie" (por confirmar) | Placa |
| Python | 3.13.5 | Placa |
| flask | 3.1.3 | Placa |
| waitress | 3.0.2 | Placa |
| numpy | 2.5.4 | Placa |
| opencv-python-headless | 4.14.0.94 | Placa |
| onnxruntime | 1.31.0 | Placa y Colab |
| Tailwind CSS (Play CDN) | 3.4.16 | Placa (se descarga en la instalación) |
| ultralytics | 8.4.178 | Colab |
| roboflow | 1.7.1 | Colab |
| onnx | 1.23.2 | Colab |
| onnxslim | 0.1.98 | Colab |

## Materiales

- Arduino UNO Q de 4 GB y su fuente USB-C.
- Un celular con navegador y cámara.
- Una computadora para configurar la placa (y para entrenar, si se repite el entrenamiento).
- Una red Wi-Fi donde estén la placa y el celular (la de la escuela o el hotspot del celular).

## Paso 1. Entrenar el modelo (opcional)

El repositorio ya trae el modelo entrenado. Este paso solo hace falta para volver a entrenarlo.

### 1.1 Conseguir el dataset en Roboflow

1. Crea una cuenta gratis en [roboflow.com](https://roboflow.com) y un *workspace* (tu espacio de trabajo).
2. Abre el dataset "Strawberry" en Roboflow Universe (7 clases, unas 2,460 imágenes).
3. Pulsa **Fork Dataset** y elige tu workspace: así se copian las imágenes con sus recuadros a tu cuenta.
4. Revisa que estén las 7 clases sin cambiarles el nombre: `angular_leafspot`, `anthracnose_fruit_rot`, `blossom_blight`, `gray_mold`, `leaf_spot`, `powdery_mildew_fruit`, `powdery_mildew_leaf`.
5. (Opcional) Sube tus propias fotos con **Upload** y etiquétalas en **Annotate**: un recuadro por lesión con su clase. Las hojas sanas van sin recuadros.
6. Genera una versión (**Versions** / **Generate**) con *Auto-Orient* y *Resize* a 640 × 640, y pulsa **Create**.
7. En esa versión pulsa **Download Dataset**, elige el formato **YOLOv8** y **Show download code**. Copia el código que aparece: trae tu clave, tu workspace, tu proyecto y el número de versión (en tu copia suele ser la 1).

### 1.2 Entrenar en Google Colab

1. Abre `entrenamiento/entrenar_colab.py` en Google Colab con GPU (Entorno de ejecución > Cambiar tipo > T4 GPU). Cada bloque marcado como "Celda" va en una celda.
2. Instala las librerías:
   ```
   !pip install -q ultralytics==8.4.178 roboflow==1.7.1 onnx==1.23.2 onnxslim==0.1.98 onnxruntime==1.31.0
   ```
3. En la celda 2, reemplaza las líneas de ejemplo por el código que copiaste de Roboflow. **No subas tu clave de API a GitHub.**
4. Entrena: `YOLO("yolov8n.pt").train(data=..., epochs=50, imgsz=640)`.
5. Evalúa con `.val()` y exporta:
   ```python
   YOLO("best.pt").export(format="onnx", imgsz=640, opset=12, simplify=True, dynamic=False)
   ```
6. Comprueba que la salida sea `(1, 11, 8400)`, renombra el archivo a `mancha_angular.onnx` y ponlo en `fresascan/modelos/`.

## Paso 2. Preparar la placa

1. Instala Arduino App Lab en la computadora, conecta la UNO Q por USB-C y sigue la configuración inicial: nombre de la placa, contraseña del usuario `arduino` y red Wi-Fi.
2. Abre la terminal de la placa desde App Lab o con `ssh arduino@<ip-de-la-placa>` y revísala:
   ```bash
   uname -m              # aarch64
   python3 --version     # Python 3.13.5
   nmcli device status   # wlan0 con NetworkManager
   hostname -I           # IP de la placa
   ```

## Paso 3. Instalar FresaScan en la placa

1. Copia la carpeta desde la computadora (o clona el repositorio directamente en la placa):
   ```bash
   scp -r fresascan arduino@<ip-de-la-placa>:~/
   # o, en la placa:
   git clone https://github.com/emmalex2404-ops/fresascan.git ~/fresascan-repo && cp -r ~/fresascan-repo/fresascan ~/fresascan
   ```
2. Con la placa conectada a internet, ejecuta el instalador:
   ```bash
   cd ~/fresascan
   bash sistema/instalar.sh
   ```
   El instalador hace, en orden:
   1. `apt-get install python3 python3-venv python3-pip sqlite3 curl`
   2. Crea el entorno virtual `.venv` y actualiza `pip` y `wheel`.
   3. `pip install -r requirements.txt` (flask, waitress, numpy, opencv-python-headless, onnxruntime).
   4. Crea las carpetas `static/vendor`, `static/subidas`, `static/resultados`, `modelos` y `datos`.
   5. Descarga Tailwind CSS 3.4.16 a `static/vendor/tailwind.js`, para que la página funcione sin internet.
   6. Imprime la versión de cada librería.
   7. Crea la base de datos `datos/fresascan.db`.

## Paso 4. Probar el modelo sin la web

```bash
scp foto_hoja.jpg arduino@<ip-de-la-placa>:~/fresascan/     # desde la computadora
cd ~/fresascan && source .venv/bin/activate                  # en la placa
python probar_modelo.py foto_hoja.jpg
```

Muestra las clases, el tiempo de análisis (mediana, mínimo y máximo) y guarda `foto_hoja_resultado.jpg` con los recuadros. Resultado en la placa del proyecto: carga 202 ms, análisis de 722 a 915 ms, mediana 792 ms.

## Paso 5. Arrancar la página web

```bash
cd ~/fresascan
source .venv/bin/activate
python app.py
```

En el celular, conectado a la misma red, abre `http://<ip-de-la-placa>:5000`. Usa **Tomar foto** o **Subir de galería** y espera el diagnóstico.

Si la red de la escuela no deja que el celular vea a la placa, conecta ambos al hotspot del celular:

```bash
sudo nmcli device wifi connect "<nombre-hotspot>" password "<clave>"
```

### Cómo decide el diagnóstico

1. El detector ajusta la foto a 640 × 640 px, el modelo propone 8,400 recuadros y se quedan los de 35 % de confianza o más, sin repetidos (NMS).
2. Si aparece Mancha Angular, ese es el diagnóstico. Si no, gana la enfermedad con mayor confianza. Si no hay nada, la hoja se reporta como "Sana".
3. Severidad por número de lesiones: 1 a 3 leve, 4 a 9 moderada, 10 o más severa.

## Para saber más: la API (opcional)

No hace falta para instalar ni usar FresaScan; es lo que la página web usa por dentro para hablar con la placa.

| Ruta | Método | Función |
| --- | --- | --- |
| `/` | GET | Página web |
| `/api/estado` | GET | Si el sistema está listo, clases del modelo y total de análisis |
| `/api/analizar` | POST | Recibe la foto (JPG, PNG, WEBP o BMP, hasta 20 MB), la analiza y guarda el registro |
| `/api/historial` | GET | Últimos análisis (20 por defecto, máximo 100) |

## Arranque automático (sin probar todavía)

`sistema/fresascan.service` arranca la web con Waitress al encender la placa. Está escrito pero no se ha probado en la placa.

```bash
sudo cp sistema/fresascan.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now fresascan
journalctl -u fresascan -f
```

## Apagado seguro

Detén el servidor con `Ctrl + C`, ejecuta `sudo shutdown -h now`, espera unos 30 segundos y desconecta la placa.

## Enfermedades que reconoce

| Clase del modelo | Enfermedad | Parte de la planta |
| --- | --- | --- |
| angular_leafspot | Mancha Angular (*Xanthomonas fragariae*) | Hoja |
| leaf_spot | Mancha foliar común (*Mycosphaerella fragariae*) | Hoja |
| powdery_mildew_leaf | Oídio en hoja (*Podosphaera aphanis*) | Hoja |
| powdery_mildew_fruit | Oídio en fruto (*Podosphaera aphanis*) | Fruto |
| gray_mold | Moho gris (*Botrytis cinerea*) | Fruto |
| anthracnose_fruit_rot | Antracnosis del fruto (*Colletotrichum acutatum*) | Fruto |
| blossom_blight | Tizón de la flor | Flor |

## Limitaciones

- Solo debe analizar plantas de fresa: con otras fotos puede inventar resultados.
- El dataset no tiene hojas sanas, así que puede haber falsos positivos.
- El dataset es público y no se tomó con el celular de la demo; se están sumando fotos propias.
- La severidad es aproximada (cuenta lesiones, no mide el área dañada).
