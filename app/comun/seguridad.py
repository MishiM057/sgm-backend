"""Contraseñas con hash y sal (RNF-02), tokens de sesión y control de roles (RF-01)."""
from datetime import datetime, timedelta, timezone

import jwt
from flask import current_app, g, request
from werkzeug.security import check_password_hash, generate_password_hash

from app.comun.errores import AccesoDenegado, NoAutenticado

ADMINISTRADOR = "ADMINISTRADOR"
CAJERO = "CAJERO"
BODEGUERO = "BODEGUERO"
TODOS = (ADMINISTRADOR, CAJERO, BODEGUERO)

ALGORITMO = "HS256"


def generar_hash(contrasena: str) -> str:
    return generate_password_hash(contrasena)


def verificar_hash(hash_guardado: str, contrasena: str) -> bool:
    return check_password_hash(hash_guardado, contrasena)


def crear_token(usuario) -> str:
    vence = datetime.now(timezone.utc) + timedelta(hours=current_app.config["HORAS_SESION"])
    datos = {"sub": str(usuario.id_usuario), "ver": usuario.version_token, "exp": vence}
    return jwt.encode(datos, current_app.config["CLAVE_JWT"], algorithm=ALGORITMO)


def autenticar(roles: tuple[str, ...]) -> None:
    """Valida el token y deja al usuario en g.usuario. El rol se lee siempre de la base."""
    from app.modulos.configuracion.repositorio import UsuarioRepositorio

    esquema, _, token = request.headers.get("Authorization", "").partition(" ")
    if esquema.lower() != "bearer" or not token:
        raise NoAutenticado("Debe iniciar sesión.")
    try:
        datos = jwt.decode(
            token,
            current_app.config["CLAVE_JWT"],
            algorithms=[ALGORITMO],
            options={"require": ["exp", "sub"]},
        )
    except jwt.PyJWTError:
        raise NoAutenticado("La sesión no es válida o ya expiró.") from None

    usuario = UsuarioRepositorio().buscar_por_id(int(datos["sub"]))
    if usuario is None or usuario.estado != "ACTIVO" or usuario.version_token != datos.get("ver"):
        raise NoAutenticado("La sesión no es válida o ya expiró.")
    if usuario.rol not in roles:
        raise AccesoDenegado("Su rol no tiene permiso para esta operación.")
    g.usuario = usuario


def usuario_actual():
    return g.usuario
