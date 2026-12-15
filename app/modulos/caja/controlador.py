"""Servicios REST de Caja. 'actual' es siempre el turno del usuario conectado."""
from flask import Blueprint

from app.comun.api import ruta
from app.comun.seguridad import ADMINISTRADOR, CAJERO, usuario_actual
from app.modulos.caja import esquemas as e
from app.modulos.caja.servicio import caja_servicio

bp = Blueprint("caja", __name__)
ROLES = (ADMINISTRADOR, CAJERO)


@ruta(bp, "POST", "/cajas/apertura", resumen="Abrir turno de caja", roles=ROLES,
      entrada=e.AperturaEntrada, salida=e.CajaSalida, estado=201)
def abrir_caja(datos):
    return caja_servicio.abrir(datos, usuario_actual().id_usuario)


@ruta(bp, "GET", "/cajas/actual", resumen="Consultar el turno activo", roles=ROLES,
      salida=e.CajaSalida)
def ver_caja_actual():
    return caja_servicio.actual(usuario_actual().id_usuario)


@ruta(bp, "POST", "/cajas/actual/movimientos", resumen="Ingreso o retiro extraordinario",
      roles=ROLES, entrada=e.MovimientoCajaEntrada, salida=e.MovimientoCajaSalida, estado=201)
def registrar_movimiento(datos):
    return caja_servicio.registrar_movimiento(datos, usuario_actual().id_usuario)


@ruta(bp, "POST", "/cajas/actual/arqueo", resumen="Iniciar el arqueo", roles=ROLES,
      descripcion="Desde este momento no se permiten ventas en el turno.", salida=e.CajaSalida)
def iniciar_arqueo():
    return caja_servicio.iniciar_arqueo(usuario_actual().id_usuario)


@ruta(bp, "DELETE", "/cajas/actual/arqueo", resumen="Cancelar el arqueo y seguir vendiendo",
      roles=ROLES, salida=e.CajaSalida)
def cancelar_arqueo():
    return caja_servicio.cancelar_arqueo(usuario_actual().id_usuario)


@ruta(bp, "POST", "/cajas/actual/cierre", resumen="Registrar el conteo y cerrar el turno",
      descripcion="El saldo esperado se muestra solo después de enviar el conteo físico.", roles=ROLES,
      entrada=e.CierreEntrada, salida=e.CierreSalida, estado=201)
def cerrar_caja(datos):
    return caja_servicio.cerrar(datos, usuario_actual().id_usuario)
