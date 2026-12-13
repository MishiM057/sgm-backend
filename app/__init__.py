"""Fábrica de la aplicación (monolito modular en capas, decisión DA-01 de la SDD)."""
import os
import secrets
from importlib import import_module
from pathlib import Path

from flask import Flask

from app import database
from app.comun.errores import registrar_manejadores
from app.comun.openapi import registrar_documentacion

# Los siete módulos de la SDD. Un módulo que todavía no se ha integrado
# al repositorio simplemente se omite, así el proyecto arranca en cada etapa.
MODULOS = (
    "configuracion",
    "proveedores",
    "inventario",
    "caja",
    "clientes",
    "ventas",
    "reportes",
)
RUTA_MODULOS = Path(__file__).parent / "modulos"


def modulos_disponibles() -> list[str]:
    return [m for m in MODULOS if (RUTA_MODULOS / m / "controlador.py").exists()]


def create_app(configuracion: dict | None = None) -> Flask:
    app = Flask(__name__, instance_path=str(Path(__file__).parent.parent / "instance"))
    instancia = Path(app.instance_path)
    app.config.update(
        BASE_DATOS=os.environ.get("SGM_BASE_DATOS", str(instancia / "sgm.db")),
        CARPETA_RESPALDOS=os.environ.get("SGM_RESPALDOS", str(instancia / "respaldos")),
        CLAVE_JWT=os.environ.get("SGM_CLAVE_JWT"),
        HORAS_SESION=8,
        MAX_CONTENT_LENGTH=1024 * 1024,
    )
    app.config.update(configuracion or {})
    app.json.ensure_ascii = False
    app.json.sort_keys = False

    if not app.config["CLAVE_JWT"]:
        app.config["CLAVE_JWT"] = _clave_local(instancia)

    registrar_manejadores(app)
    database.iniciar(app, [RUTA_MODULOS / m / "esquema.sql" for m in modulos_disponibles()])
    for nombre in modulos_disponibles():
        controlador = import_module(f"app.modulos.{nombre}.controlador")
        app.register_blueprint(controlador.bp, url_prefix="/api")
    registrar_documentacion(app)
    return app


def _clave_local(instancia: Path) -> str:
    """Genera una clave para firmar los tokens y la guarda fuera del repositorio."""
    archivo = instancia / "clave_jwt.txt"
    if not archivo.exists():
        instancia.mkdir(parents=True, exist_ok=True)
        archivo.write_text(secrets.token_hex(32), encoding="utf-8")
    return archivo.read_text(encoding="utf-8").strip()
