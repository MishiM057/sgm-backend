"""Servicios REST de Inventario: recepciones, lotes, ajustes, alertas y etiquetas."""
from flask import Blueprint

from app.comun.api import archivo, ruta
from app.comun.seguridad import ADMINISTRADOR, BODEGUERO, usuario_actual
from app.modulos.configuracion.esquemas import ProductoSalida
from app.modulos.inventario import esquemas as e
from app.modulos.inventario.servicio import inventario_servicio

bp = Blueprint("inventario", __name__)
ROLES = (ADMINISTRADOR, BODEGUERO)


@ruta(bp, "POST", "/recepciones", resumen="Registrar ingreso de mercadería", roles=ROLES,
      descripcion="Aumenta el stock, crea los lotes y actualiza el estado de la orden de compra.",
      entrada=e.RecepcionEntrada, salida=e.RecepcionSalida, estado=201)
def registrar_recepcion(datos):
    return inventario_servicio.recibir(datos, usuario_actual().id_usuario)


@ruta(bp, "GET", "/inventario/alertas", resumen="Productos con stock en el mínimo o menos",
      roles=ROLES, salida=ProductoSalida)
def ver_alertas():
    return inventario_servicio.alertas()


@ruta(bp, "GET", "/inventario/lotes", resumen="Lotes con existencias y su caducidad", roles=ROLES,
      consulta=e.LoteFiltros, salida=e.LoteSalida)
def buscar_lotes(filtros):
    return inventario_servicio.buscar_lotes(filtros)


@ruta(bp, "GET", "/inventario/movimientos", resumen="Historial de movimientos de stock",
      roles=ROLES, consulta=e.MovimientoFiltros, salida=e.MovimientoSalida)
def buscar_movimientos(filtros):
    return inventario_servicio.buscar_movimientos(filtros)


@ruta(bp, "POST", "/inventario/ajustes", resumen="Ajustar stock por merma o daño", roles=ROLES,
      descripcion="Exige motivo y autorización de un Administrador. Queda en la bitácora.",
      entrada=e.AjusteEntrada, salida=ProductoSalida)
def ajustar_stock(datos):
    return inventario_servicio.ajustar(datos, usuario_actual())


@ruta(bp, "POST", "/inventario/etiquetas", resumen="Generar etiquetas de precio en PDF",
      roles=ROLES, entrada=e.EtiquetasEntrada, archivos=("application/pdf",))
def generar_etiquetas(datos):
    return archivo(inventario_servicio.etiquetas(datos), "application/pdf", "etiquetas.pdf")
