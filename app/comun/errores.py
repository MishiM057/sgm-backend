"""Errores de negocio y su conversión a la respuesta estándar {data, errors}."""
import sqlite3

from flask import Flask, jsonify
from pydantic import ValidationError
from werkzeug.exceptions import HTTPException


class ErrorNegocio(Exception):
    """Regla incumplida. La lanza el servicio y el controlador no la captura."""

    estado = 409

    def __init__(self, mensaje: str, campo: str | None = None):
        super().__init__(mensaje)
        self.mensaje = mensaje
        self.campo = campo


class DatoInvalido(ErrorNegocio):
    estado = 422


class NoEncontrado(ErrorNegocio):
    estado = 404


class NoAutenticado(ErrorNegocio):
    estado = 401


class AccesoDenegado(ErrorNegocio):
    estado = 403


_MENSAJES = {
    "missing": "El campo es obligatorio.",
    "extra_forbidden": "El campo no está permitido.",
    "string_type": "Debe ser un texto.",
    "string_too_short": "Debe tener al menos {min_length} caracteres.",
    "string_too_long": "Debe tener como máximo {max_length} caracteres.",
    "string_pattern_mismatch": "El formato no es válido.",
    "greater_than": "Debe ser mayor que {gt}.",
    "greater_than_equal": "Debe ser mayor o igual que {ge}.",
    "less_than": "Debe ser menor que {lt}.",
    "less_than_equal": "Debe ser menor o igual que {le}.",
    "literal_error": "Debe ser uno de estos valores: {expected}.",
    "decimal_parsing": "Debe ser un número.",
    "decimal_type": "Debe ser un número.",
    "decimal_max_places": "Admite como máximo {decimal_places} decimales.",
    "int_parsing": "Debe ser un número entero.",
    "int_type": "Debe ser un número entero.",
    "int_from_float": "Debe ser un número entero.",
    "bool_parsing": "Debe ser verdadero o falso.",
    "date_from_datetime_parsing": "Debe ser una fecha con formato AAAA-MM-DD.",
    "date_parsing": "Debe ser una fecha con formato AAAA-MM-DD.",
    "too_short": "Debe contener al menos {min_length} elemento(s).",
    "too_long": "Debe contener como máximo {max_length} elementos.",
}


def _mensaje(error: dict) -> str:
    if error["type"] == "value_error":
        return str(error["ctx"]["error"])
    plantilla = _MENSAJES.get(error["type"])
    return plantilla.format(**error.get("ctx", {})) if plantilla else error["msg"]


def respuesta_error(estado: int, errores: list[tuple[str, str | None]]):
    cuerpo = [{"codigo": estado, "mensaje": m, "campo": c} for m, c in errores]
    return jsonify({"data": [], "errors": cuerpo}), estado


def registrar_manejadores(app: Flask) -> None:
    @app.errorhandler(ErrorNegocio)
    def negocio(error):
        return respuesta_error(error.estado, [(error.mensaje, error.campo)])

    @app.errorhandler(ValidationError)
    def validacion(error):
        detalle = [
            (_mensaje(e), ".".join(str(parte) for parte in e["loc"]) or None)
            for e in error.errors()
        ]
        return respuesta_error(422, detalle)

    @app.errorhandler(sqlite3.IntegrityError)
    def integridad(error):
        app.logger.warning("Restricción de la base de datos: %s", error)
        return respuesta_error(409, [("La operación incumple una restricción de los datos.", None)])

    @app.errorhandler(HTTPException)
    def http(error):
        textos = {
            400: "La petición no es válida.",
            404: "El recurso solicitado no existe.",
            405: "Método HTTP no permitido para esta ruta.",
            413: "La petición es demasiado grande.",
        }
        return respuesta_error(error.code, [(textos.get(error.code, error.description), None)])

    @app.errorhandler(Exception)
    def inesperado(error):
        app.logger.exception("Error no controlado")
        return respuesta_error(500, [("Ocurrió un error interno. Intente nuevamente.", None)])
