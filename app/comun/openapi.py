"""Genera la documentación OpenAPI a partir de los controladores y publica Swagger UI."""
import re

from flask import Flask, jsonify, redirect
from pydantic.json_schema import models_json_schema

from app.comun.esquemas import ErrorRest

ERRORES = {
    401: "No ha iniciado sesión o la sesión expiró",
    403: "El rol o la autorización no permiten la operación",
    404: "No existe el registro",
    409: "La operación incumple una regla del negocio",
    422: "Datos inválidos",
}

ETIQUETAS = {"configuracion": "Configuración"}  # Nombres que llevan tilde

PAGINA = """<!doctype html>
<html lang="es">
<head>
  <meta charset="utf-8">
  <title>SGM - Documentación de servicios</title>
  <link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/swagger-ui-dist@5/swagger-ui.css">
</head>
<body>
  <div id="swagger"><p>Cargando Swagger UI (requiere conexión a Internet)...</p></div>
  <script src="https://cdn.jsdelivr.net/npm/swagger-ui-dist@5/swagger-ui-bundle.js"></script>
  <script>
    SwaggerUIBundle({
      url: "/openapi.json", dom_id: "#swagger",
      persistAuthorization: true, docExpansion: "none"
    });
  </script>
</body>
</html>"""


def _etiqueta(modulo: str) -> str:
    return ETIQUETAS.get(modulo, modulo.capitalize())


def registrar_documentacion(app: Flask) -> None:
    @app.get("/")
    def inicio():
        return redirect("/docs")

    @app.get("/docs")
    def documentacion():
        return PAGINA

    @app.get("/openapi.json")
    def especificacion():
        return jsonify(generar(app))


def _parametros(regla, consulta) -> list[dict]:
    parametros = [
        {
            "name": nombre,
            "in": "path",
            "required": True,
            "schema": {"type": "integer" if f"<int:{nombre}>" in regla.rule else "string"},
        }
        for nombre in re.findall(r"<(?:\w+:)?(\w+)>", regla.rule)
    ]
    if consulta:
        esquema = consulta.model_json_schema()
        for nombre, propiedad in esquema["properties"].items():
            propiedad = dict(propiedad)
            descripcion = propiedad.pop("description", "")
            propiedad.pop("title", None)
            opciones = [o for o in propiedad.pop("anyOf", []) if o.get("type") != "null"]
            if opciones:  # Campo opcional: se documenta solo el tipo útil
                propiedad.pop("default", None)
                propiedad = {**opciones[0], **propiedad}
            parametros.append(
                {
                    "name": nombre,
                    "in": "query",
                    "required": nombre in esquema.get("required", []),
                    "description": descripcion,
                    "schema": propiedad,
                }
            )
    return parametros


def generar(app: Flask) -> dict:
    servicios = []
    for regla in app.url_map.iter_rules():
        datos = getattr(app.view_functions[regla.endpoint], "documentacion", None)
        if datos:
            servicios.append((regla, datos))

    modelos = {(ErrorRest, "serialization"): None}
    for _, datos in servicios:
        if datos["entrada"]:
            modelos[(datos["entrada"], "validation")] = None
        if datos["salida"]:
            modelos[(datos["salida"], "serialization")] = None
    referencias, definiciones = models_json_schema(
        list(modelos), ref_template="#/components/schemas/{model}"
    )
    ref_error = referencias[(ErrorRest, "serialization")]

    def sobre(items: dict) -> dict:
        return {
            "type": "object",
            "properties": {
                "data": {"type": "array", "items": items},
                "errors": {"type": "array", "items": ref_error},
            },
        }

    rutas: dict = {}
    for regla, datos in servicios:
        contenido = {}
        if datos["salida"]:
            ref = referencias[(datos["salida"], "serialization")]
            contenido["application/json"] = {"schema": sobre(ref)}
        for tipo in datos["archivos"]:
            contenido[tipo] = {"schema": {"type": "string", "format": "binary"}}

        respuestas = {str(datos["estado"]): {"description": "Operación correcta", "content": contenido}}
        for codigo, texto in ERRORES.items():
            if codigo == 403 and datos["roles"] is None:
                continue
            respuestas[str(codigo)] = {
                "description": texto,
                "content": {"application/json": {"schema": sobre({})}},
            }

        permisos = "Público" if datos["roles"] is None else ", ".join(datos["roles"])
        modulo, funcion = regla.endpoint.split(".")
        operacion = {
            "tags": [_etiqueta(modulo)],
            "summary": datos["resumen"],
            "description": f"{datos['descripcion']}\n\n**Acceso:** {permisos}".strip(),
            "operationId": f"{modulo}_{funcion}",
            "parameters": _parametros(regla, datos["consulta"]),
            "responses": respuestas,
            "security": [] if datos["roles"] is None else [{"sesion": []}],
        }
        if datos["entrada"]:
            ref = referencias[(datos["entrada"], "validation")]
            operacion["requestBody"] = {
                "required": True,
                "content": {"application/json": {"schema": ref}},
            }
        camino = re.sub(r"<(?:\w+:)?(\w+)>", r"{\1}", regla.rule)
        for metodo in regla.methods - {"HEAD", "OPTIONS"}:
            rutas.setdefault(camino, {})[metodo.lower()] = operacion

    return {
        "openapi": "3.1.0",
        "info": {
            "title": "Sistema de Gestión de Minimercado (SGM)",
            "version": "1.0.0",
            "description": (
                "Backend del Grupo 10. Para usar los servicios: ejecutar "
                "**POST /api/auth/login**, copiar el token y pegarlo en **Authorize**."
            ),
        },
        "tags": [{"name": _etiqueta(nombre)} for nombre in app.blueprints],
        "paths": rutas,
        "components": {
            "schemas": definiciones.get("$defs", {}),
            "securitySchemes": {
                "sesion": {"type": "http", "scheme": "bearer", "bearerFormat": "JWT"}
            },
        },
    }
