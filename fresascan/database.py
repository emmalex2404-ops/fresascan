"""
database.py - Esquema e inicialización de la base de datos SQLite de FresaScan.

Uso directo (crea la base si no existe y muestra las últimas filas):
    python database.py
"""
import os
import sqlite3
from datetime import datetime

BASE = os.path.dirname(os.path.abspath(__file__))
RUTA_DB = os.environ.get("RUTA_DB", os.path.join(BASE, "datos", "fresascan.db"))

ESQUEMA = """
CREATE TABLE IF NOT EXISTS analisis (
    id                    INTEGER PRIMARY KEY AUTOINCREMENT,
    timestamp             TEXT    NOT NULL,                 -- ISO 8601 local: 2026-10-15T14:32:05
    plaga_detectada       TEXT    NOT NULL,                 -- 'Sana' | 'Mancha Angular' | ...
    confianza             REAL    NOT NULL DEFAULT 0
                          CHECK (confianza BETWEEN 0 AND 100), -- porcentaje 0-100
    ruta_imagen           TEXT    NOT NULL,                 -- imagen procesada (con recuadros), relativa a /static
    tratamiento_sugerido  TEXT    NOT NULL,                 -- texto plano, una recomendación por línea
    -- Columnas extra recomendadas (opcionales, útiles para depurar y para la demo)
    ruta_original         TEXT,                             -- foto sin procesar, relativa a /static
    num_detecciones       INTEGER NOT NULL DEFAULT 0,
    severidad             TEXT,                             -- 'Ninguna' | 'Leve' | 'Moderada' | 'Severa'
    tiempo_inferencia_ms  INTEGER
);
CREATE INDEX IF NOT EXISTS idx_analisis_timestamp ON analisis (timestamp DESC);
"""


def conectar():
    """Abre una conexión nueva. SQLite es un archivo: abrir/cerrar por petición es barato y seguro."""
    con = sqlite3.connect(RUTA_DB, timeout=10)
    con.row_factory = sqlite3.Row
    return con


def inicializar_db():
    """Crea la carpeta, el archivo .db y la tabla si no existen. Se llama al arrancar Flask."""
    os.makedirs(os.path.dirname(RUTA_DB), exist_ok=True)
    with conectar() as con:
        # WAL: lecturas (historial) y escrituras (nuevo análisis) no se bloquean entre sí.
        con.execute("PRAGMA journal_mode=WAL;")
        con.execute("PRAGMA synchronous=NORMAL;")
        con.executescript(ESQUEMA)
    return RUTA_DB


def insertar_analisis(timestamp, plaga_detectada, confianza, ruta_imagen, tratamiento_sugerido,
                      ruta_original=None, num_detecciones=0, severidad=None, tiempo_inferencia_ms=None):
    with conectar() as con:
        cur = con.execute(
            """INSERT INTO analisis (timestamp, plaga_detectada, confianza, ruta_imagen,
                                     tratamiento_sugerido, ruta_original, num_detecciones,
                                     severidad, tiempo_inferencia_ms)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (timestamp, plaga_detectada, round(float(confianza), 1), ruta_imagen,
             tratamiento_sugerido, ruta_original, int(num_detecciones), severidad,
             tiempo_inferencia_ms),
        )
        return cur.lastrowid


def listar_analisis(limite=20):
    with conectar() as con:
        filas = con.execute(
            "SELECT * FROM analisis ORDER BY id DESC LIMIT ?", (int(limite),)
        ).fetchall()
    return [dict(f) for f in filas]


def contar_analisis():
    with conectar() as con:
        return con.execute("SELECT COUNT(*) FROM analisis").fetchone()[0]


if __name__ == "__main__":
    ruta = inicializar_db()
    print(f"Base de datos lista en: {ruta}")
    print(f"Registros: {contar_analisis()}")
    for fila in listar_analisis(5):
        print(f"  #{fila['id']} {fila['timestamp']} {fila['plaga_detectada']} {fila['confianza']}%")
    print(f"Hora del sistema: {datetime.now().isoformat(timespec='seconds')}")
