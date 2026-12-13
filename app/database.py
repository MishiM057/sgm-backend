"""Conexión a SQLite, transacciones atómicas (DA-03, RNF-03) y respaldo diario (RNF-04)."""
import sqlite3
from contextlib import contextmanager
from datetime import date
from decimal import Decimal
from pathlib import Path

from flask import Flask, current_app, g

# El dinero y las cantidades se manejan como Decimal en Python, nunca como float.
sqlite3.register_adapter(Decimal, str)
sqlite3.register_adapter(date, date.isoformat)
sqlite3.register_converter("DECIMAL", lambda valor: Decimal(valor.decode()))
sqlite3.register_converter("BOOLEAN", lambda valor: valor != b"0")

RESPALDOS_CONSERVADOS = 30


def _conectar(ruta: str) -> sqlite3.Connection:
    # isolation_level=None: las transacciones se abren solo con transaccion().
    conexion = sqlite3.connect(
        ruta, timeout=10, isolation_level=None, detect_types=sqlite3.PARSE_DECLTYPES
    )
    conexion.row_factory = sqlite3.Row
    conexion.execute("PRAGMA foreign_keys = ON")
    return conexion


def obtener_conexion() -> sqlite3.Connection:
    """Una conexión por petición HTTP."""
    if "conexion" not in g:
        g.conexion = _conectar(current_app.config["BASE_DATOS"])
    return g.conexion


@contextmanager
def transaccion():
    """Todo lo que ocurre dentro se confirma completo o se revierte completo.

    BEGIN IMMEDIATE toma el bloqueo de escritura desde el inicio: dos cajas no
    pueden leer el mismo stock y venderlo dos veces. Si ya hay una transacción
    abierta, el bloque se une a ella.
    """
    conexion = obtener_conexion()
    if conexion.in_transaction:
        yield conexion
        return
    conexion.execute("BEGIN IMMEDIATE")
    try:
        yield conexion
    except BaseException:
        conexion.rollback()
        raise
    conexion.commit()


def iniciar(app: Flask, esquemas: list[Path]) -> None:
    Path(app.config["BASE_DATOS"]).parent.mkdir(parents=True, exist_ok=True)
    conexion = _conectar(app.config["BASE_DATOS"])
    try:
        for esquema in esquemas:
            if esquema.exists():
                conexion.executescript(esquema.read_text(encoding="utf-8"))
    finally:
        conexion.close()

    @app.teardown_appcontext
    def cerrar(_error):
        abierta = g.pop("conexion", None)
        if abierta is not None:
            abierta.close()

    @app.before_request
    def respaldo_diario():
        if app.extensions.get("ultimo_respaldo") != date.today():
            respaldar()
            app.extensions["ultimo_respaldo"] = date.today()


def respaldar() -> Path:
    """Copia la base una vez al día, con la primera petición de la jornada."""
    carpeta = Path(current_app.config["CARPETA_RESPALDOS"])
    carpeta.mkdir(parents=True, exist_ok=True)
    destino = carpeta / f"sgm_{date.today().isoformat()}.db"
    if not destino.exists():
        temporal = destino.with_suffix(".tmp")
        copia = sqlite3.connect(temporal)
        try:
            obtener_conexion().backup(copia)
        finally:
            copia.close()
        temporal.replace(destino)
        for antiguo in sorted(carpeta.glob("sgm_*.db"))[:-RESPALDOS_CONSERVADOS]:
            antiguo.unlink()
    return destino
