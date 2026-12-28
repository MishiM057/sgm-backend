"""T02.04 - Seguridad: token real y repositorio de usuarios simulado."""
from datetime import datetime, timedelta, timezone
from unittest.mock import patch

import jwt
import pytest
from flask import Flask

from app.comun.errores import AccesoDenegado, NoAutenticado
from app.comun.seguridad import (
    ADMINISTRADOR, CAJERO, autenticar, crear_token, generar_hash,
    usuario_actual, verificar_hash,
)
from app.modulos.configuracion.modelo import Usuario

CLAVE_JWT = "clave-ficticia-exclusiva-para-pruebas-unitarias"


@pytest.fixture
def contexto():
    aplicacion = Flask(__name__)
    aplicacion.config.update(CLAVE_JWT=CLAVE_JWT, HORAS_SESION=8)
    return aplicacion


@pytest.fixture
def usuario():
    return Usuario("Usuario Prueba", "0100000009", "prueba", "hash",
                   ADMINISTRADOR, version_token=3, id_usuario=7)


def token(contexto, usuario):
    with contexto.app_context():
        return crear_token(usuario)


def test_hash_con_sal_y_verificacion():
    clave = " Clave.Ficticia1 "
    primero = generar_hash(clave)
    segundo = generar_hash(clave)

    assert primero != clave
    assert primero != segundo
    assert verificar_hash(primero, clave) is True
    assert verificar_hash(segundo, clave) is True
    assert verificar_hash(primero, "incorrecta") is False
    assert verificar_hash(primero, clave.strip()) is False


def test_token_incluye_identidad_version_y_expiracion(contexto, usuario):
    antes = datetime.now(timezone.utc)
    firmado = token(contexto, usuario)
    despues = datetime.now(timezone.utc)
    datos = jwt.decode(firmado, CLAVE_JWT, algorithms=["HS256"])

    assert datos["sub"] == "7"
    assert datos["ver"] == 3
    assert int((antes + timedelta(hours=8)).timestamp()) <= datos["exp"]
    assert datos["exp"] <= int((despues + timedelta(hours=8)).timestamp())


def test_token_valido_carga_usuario_de_repositorio(contexto, usuario):
    firmado = token(contexto, usuario)
    with patch("app.modulos.configuracion.repositorio.UsuarioRepositorio", autospec=True) as repo:
        repo.return_value.buscar_por_id.return_value = usuario
        with contexto.test_request_context(headers={"Authorization": f"Bearer {firmado}"}):
            autenticar((ADMINISTRADOR,))
            assert usuario_actual() is usuario
        repo.return_value.buscar_por_id.assert_called_once_with(7)


@pytest.mark.parametrize("cabecera", [None, "Basic cualquiera", "Bearer", "Bearer invalido"])
def test_rechaza_cabecera_o_token_invalido(contexto, cabecera):
    headers = {"Authorization": cabecera} if cabecera is not None else {}
    with patch("app.modulos.configuracion.repositorio.UsuarioRepositorio", autospec=True) as repo:
        with contexto.test_request_context(headers=headers):
            with pytest.raises(NoAutenticado) as error:
                autenticar((ADMINISTRADOR,))
            assert error.value.estado == 401
        repo.assert_not_called()


@pytest.mark.parametrize("tipo", ["expirado", "otra_firma"])
def test_rechaza_token_expirado_o_firma_incorrecta(contexto, tipo):
    ahora = datetime.now(timezone.utc)
    expira = ahora - timedelta(minutes=1) if tipo == "expirado" else ahora + timedelta(minutes=5)
    clave = CLAVE_JWT if tipo == "expirado" else "otra-clave-ficticia-con-suficientes-caracteres"
    firmado = jwt.encode({"sub": "7", "ver": 3, "exp": expira}, clave, algorithm="HS256")
    with patch("app.modulos.configuracion.repositorio.UsuarioRepositorio", autospec=True) as repo:
        with contexto.test_request_context(headers={"Authorization": f"Bearer {firmado}"}):
            with pytest.raises(NoAutenticado):
                autenticar((ADMINISTRADOR,))
        repo.assert_not_called()


@pytest.mark.parametrize("caso", ["inexistente", "inactivo", "version_anterior"])
def test_rechaza_sesion_revocada(contexto, usuario, caso):
    firmado = token(contexto, usuario)
    if caso == "inactivo":
        usuario.estado = "INACTIVO"
    if caso == "version_anterior":
        usuario.version_token += 1
    with patch("app.modulos.configuracion.repositorio.UsuarioRepositorio", autospec=True) as repo:
        repo.return_value.buscar_por_id.return_value = None if caso == "inexistente" else usuario
        with contexto.test_request_context(headers={"Authorization": f"Bearer {firmado}"}):
            with pytest.raises(NoAutenticado):
                autenticar((ADMINISTRADOR,))
        repo.return_value.buscar_por_id.assert_called_once_with(7)


def test_el_rol_actual_determina_el_permiso(contexto, usuario):
    firmado = token(contexto, usuario)
    usuario.rol = CAJERO
    with patch("app.modulos.configuracion.repositorio.UsuarioRepositorio", autospec=True) as repo:
        repo.return_value.buscar_por_id.return_value = usuario
        with contexto.test_request_context(headers={"Authorization": f"Bearer {firmado}"}):
            with pytest.raises(AccesoDenegado) as error:
                autenticar((ADMINISTRADOR,))
            assert error.value.estado == 403
