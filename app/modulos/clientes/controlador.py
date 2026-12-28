"""Servicios REST de Clientes."""
from flask import Blueprint

from app.comun.api import ruta
from app.comun.seguridad import ADMINISTRADOR, CAJERO
from app.modulos.clientes import esquemas as e
from app.modulos.clientes.servicio import cliente_servicio

bp = Blueprint("clientes", __name__)
ROLES = (ADMINISTRADOR, CAJERO)


@ruta(bp, "GET", "/clientes", resumen="Buscar clientes", roles=ROLES,
      consulta=e.ClienteFiltros, salida=e.ClienteSalida)
def buscar_clientes(filtros):
    return cliente_servicio.buscar(filtros)


@ruta(bp, "GET", "/clientes/<int:id_cliente>", resumen="Consultar un cliente", roles=ROLES,
      salida=e.ClienteSalida)
def obtener_cliente(id_cliente):
    return cliente_servicio.obtener(id_cliente)


@ruta(bp, "POST", "/clientes", resumen="Registrar cliente", roles=ROLES,
      entrada=e.ClienteEntrada, salida=e.ClienteSalida, estado=201)
def crear_cliente(datos):
    return cliente_servicio.crear(datos)


@ruta(bp, "PUT", "/clientes/<int:id_cliente>", resumen="Actualizar cliente", roles=ROLES,
      entrada=e.ClienteEntrada, salida=e.ClienteSalida)
def editar_cliente(id_cliente, datos):
    return cliente_servicio.editar(id_cliente, datos)


@ruta(bp, "GET", "/clientes/<int:id_cliente>/ficha", resumen="Historial y preferencias de compra",
      roles=ROLES, salida=e.FichaSalida)
def ver_ficha(id_cliente):
    return cliente_servicio.ficha(id_cliente)
