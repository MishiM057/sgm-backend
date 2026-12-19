"""Servicios REST de Ventas: promociones, venta activa, cobro y comprobantes."""
from flask import Blueprint

from app.comun.api import archivo, ruta
from app.comun.esquemas import CambioEstado
from app.comun.seguridad import ADMINISTRADOR, CAJERO, usuario_actual
from app.modulos.ventas import esquemas as e
from app.modulos.ventas.servicio import promocion_servicio, venta_servicio
from app.modulos.ventas.ticket import generar_ticket

bp = Blueprint("ventas", __name__)
ROLES = (ADMINISTRADOR, CAJERO)
SOLO_ADMIN = (ADMINISTRADOR,)


@ruta(bp, "GET", "/promociones", resumen="Listar promociones", roles=ROLES, salida=e.PromocionSalida)
def listar_promociones():
    return promocion_servicio.listar()


@ruta(bp, "POST", "/promociones", resumen="Crear promoción por fechas", roles=SOLO_ADMIN,
      entrada=e.PromocionEntrada, salida=e.PromocionSalida, estado=201)
def crear_promocion(datos):
    return promocion_servicio.crear(datos)


@ruta(bp, "PATCH", "/promociones/<int:id_promocion>/estado", resumen="Activar o desactivar promoción",
      roles=SOLO_ADMIN, entrada=CambioEstado, salida=e.PromocionSalida)
def cambiar_estado_promocion(id_promocion, datos):
    return promocion_servicio.cambiar_estado(id_promocion, datos.estado)


@ruta(bp, "POST", "/ventas/cotizar", resumen="Calcular la venta activa", roles=ROLES,
      descripcion="Se llama con cada producto escaneado. Valida la caja y el stock, aplica las "
                  "promociones y calcula los impuestos, sin guardar la venta.",
      entrada=e.CotizacionEntrada, salida=e.CotizacionSalida)
def cotizar_venta(datos):
    return venta_servicio.cotizar(datos, usuario_actual())


@ruta(bp, "POST", "/ventas", resumen="Cobrar y confirmar la venta", roles=ROLES,
      descripcion="Registra venta, pagos, inventario, caja y comprobante en una sola transacción.",
      entrada=e.VentaEntrada, salida=e.VentaSalida, estado=201)
def confirmar_venta(datos):
    return venta_servicio.confirmar(datos, usuario_actual())


@ruta(bp, "GET", "/ventas", resumen="Consultar ventas", roles=ROLES,
      consulta=e.VentaFiltros, salida=e.VentaSalida)
def buscar_ventas(filtros):
    return venta_servicio.buscar(filtros, usuario_actual())


@ruta(bp, "GET", "/ventas/<int:id_venta>", resumen="Consultar una venta", roles=ROLES,
      salida=e.VentaSalida)
def obtener_venta(id_venta):
    return venta_servicio.obtener(id_venta, usuario_actual())


@ruta(bp, "GET", "/ventas/<int:id_venta>/comprobante", resumen="Comprobante en JSON", roles=ROLES,
      salida=e.ComprobanteSalida)
def ver_comprobante(id_venta):
    return venta_servicio.comprobante(id_venta, usuario_actual())


@ruta(bp, "GET", "/ventas/<int:id_venta>/comprobante.pdf", roles=ROLES,
      resumen="Comprobante en PDF de 80 mm para imprimir", archivos=("application/pdf",))
def imprimir_comprobante(id_venta):
    datos = e.ComprobanteSalida.model_validate(venta_servicio.comprobante(id_venta, usuario_actual()))
    return archivo(generar_ticket(datos), "application/pdf", f"comprobante_{datos.numero}.pdf")


@ruta(bp, "POST", "/ventas/<int:id_venta>/anular", resumen="Anular un comprobante",
      roles=SOLO_ADMIN, descripcion="Solo mientras siga abierto el turno de caja de la venta.",
      entrada=e.AnulacionEntrada, salida=e.VentaSalida)
def anular_venta(id_venta, datos):
    return venta_servicio.anular(id_venta, datos.motivo, usuario_actual())
