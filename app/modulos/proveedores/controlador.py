"""Servicios REST de Proveedores y órdenes de compra."""
from flask import Blueprint

from app.comun.api import ruta
from app.comun.seguridad import ADMINISTRADOR, BODEGUERO, usuario_actual
from app.modulos.proveedores import esquemas as e
from app.modulos.proveedores.servicio import orden_servicio, proveedor_servicio

bp = Blueprint("proveedores", __name__)
ROLES = (ADMINISTRADOR, BODEGUERO)


@ruta(bp, "GET", "/proveedores", resumen="Buscar proveedores", roles=ROLES,
      consulta=e.ProveedorFiltros, salida=e.ProveedorSalida)
def buscar_proveedores(filtros):
    return proveedor_servicio.buscar(filtros)


@ruta(bp, "GET", "/proveedores/<int:id_proveedor>", resumen="Consultar un proveedor", roles=ROLES,
      salida=e.ProveedorSalida)
def obtener_proveedor(id_proveedor):
    return proveedor_servicio.obtener(id_proveedor)


@ruta(bp, "POST", "/proveedores", resumen="Registrar proveedor", roles=ROLES,
      entrada=e.ProveedorEntrada, salida=e.ProveedorSalida, estado=201)
def crear_proveedor(datos):
    return proveedor_servicio.crear(datos)


@ruta(bp, "PUT", "/proveedores/<int:id_proveedor>", resumen="Actualizar proveedor", roles=ROLES,
      entrada=e.ProveedorEntrada, salida=e.ProveedorSalida)
def editar_proveedor(id_proveedor, datos):
    return proveedor_servicio.editar(id_proveedor, datos)


@ruta(bp, "GET", "/ordenes-compra", resumen="Historial de compras con filtros", roles=ROLES,
      consulta=e.OrdenFiltros, salida=e.OrdenSalida)
def buscar_ordenes(filtros):
    return orden_servicio.buscar(filtros)


@ruta(bp, "GET", "/ordenes-compra/<int:id_orden>", resumen="Consultar una orden de compra",
      roles=ROLES, salida=e.OrdenSalida)
def obtener_orden(id_orden):
    return orden_servicio.obtener(id_orden)


@ruta(bp, "POST", "/ordenes-compra", resumen="Crear orden de compra", roles=ROLES,
      entrada=e.OrdenEntrada, salida=e.OrdenSalida, estado=201)
def crear_orden(datos):
    return orden_servicio.crear(datos, usuario_actual().id_usuario)


@ruta(bp, "POST", "/ordenes-compra/<int:id_orden>/anular", resumen="Anular una orden pendiente",
      roles=ROLES, salida=e.OrdenSalida)
def anular_orden(id_orden):
    return orden_servicio.anular(id_orden, usuario_actual().id_usuario)
