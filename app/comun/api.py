"""Decorador de los controladores: permisos, validación, respuesta y documentación."""
from functools import wraps

from flask import Blueprint, Response, jsonify, request
from pydantic import BaseModel

from app.comun.errores import DatoInvalido
from app.comun.seguridad import TODOS, autenticar


def ruta(
    bp: Blueprint,
    metodo: str,
    patron: str,
    *,
    resumen: str,
    descripcion: str = "",
    roles: tuple[str, ...] = TODOS,
    publico: bool = False,
    entrada: type[BaseModel] | None = None,
    consulta: type[BaseModel] | None = None,
    salida: type[BaseModel] | None = None,
    estado: int = 200,
    archivos: tuple[str, ...] = (),
):
    """Publica una función como servicio REST y guarda los datos que Swagger necesita.

    La función recibe 'datos' (cuerpo validado) y 'filtros' (parámetros validados)
    cuando se declaran los esquemas 'entrada' y 'consulta'.
    """

    def decorador(funcion):
        @wraps(funcion)
        def vista(**argumentos):
            if not publico:
                autenticar(roles)
            if entrada:
                cuerpo = request.get_json(silent=True)
                if not isinstance(cuerpo, dict):
                    raise DatoInvalido("El cuerpo debe ser un objeto JSON válido.")
                argumentos["datos"] = entrada.model_validate(cuerpo)
            if consulta:
                enviados = {k: v for k, v in request.args.items() if v != ""}
                argumentos["filtros"] = consulta.model_validate(enviados)
            resultado = funcion(**argumentos)
            if isinstance(resultado, Response):
                return resultado
            return responder(resultado, salida, estado)

        vista.documentacion = {
            "resumen": resumen,
            "descripcion": descripcion,
            "roles": None if publico else roles,
            "entrada": entrada,
            "consulta": consulta,
            "salida": salida,
            "estado": estado,
            "archivos": archivos,
        }
        bp.add_url_rule(patron, endpoint=funcion.__name__, view_func=vista, methods=[metodo])
        return vista

    return decorador


def responder(resultado, salida: type[BaseModel], estado: int = 200):
    """Respuesta estándar de la Figura 1 (ResponseRest): data y errors son listas."""
    elementos = resultado if isinstance(resultado, list) else [resultado]
    data = [salida.model_validate(e).model_dump(mode="json") for e in elementos]
    return jsonify({"data": data, "errors": []}), estado


def archivo(contenido: bytes, tipo: str, nombre: str) -> Response:
    disposicion = "attachment" if tipo.startswith("text/csv") else "inline"
    return Response(
        contenido,
        content_type=tipo,
        headers={"Content-Disposition": f'{disposicion}; filename="{nombre}"'},
    )
