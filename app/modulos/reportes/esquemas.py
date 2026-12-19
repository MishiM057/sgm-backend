"""Datos de entrada y salida de los servicios de Reportes."""
from datetime import date, datetime
from typing import Literal

from pydantic import Field

from app.comun.esquemas import Cantidad, Dinero, Entrada, RangoFechas, Salida
from app.modulos.caja.esquemas import CierreSalida, MovimientoCajaSalida

EstadoInventario = Literal["NORMAL", "BAJO_STOCK", "AGOTADO", "PROXIMO_A_VENCER"]


class ConFormato(Entrada):
    formato: Literal["json", "csv", "pdf"] = "json"


class InventarioFiltros(ConFormato):
    id_categoria: int | None = None
    estado: EstadoInventario | None = None
    dias_vencer: int = Field(30, ge=0, le=365, description="Días para considerar próximo a vencer")


class VentasFiltros(ConFormato, RangoFechas):
    id_categoria: int | None = None
    id_producto: int | None = None
    id_usuario: int | None = Field(None, description="Cajero")


class CierresFiltros(RangoFechas):
    id_usuario: int | None = Field(None, description="Cajero")


class InformeFiltros(Entrada):
    formato: Literal["json", "pdf"] = "json"


class FrecuentesFiltros(ConFormato, RangoFechas):
    limite: int = Field(50, ge=1, le=500)


class ItemInventarioSalida(Salida):
    codigo_barras: str
    producto: str
    categoria: str
    estados: list[str]
    cantidad: Cantidad
    costo_unitario: Dinero
    precio_venta: Dinero
    valorizacion: Dinero
    proxima_caducidad: date | None


class InventarioSalida(Salida):
    items: list[ItemInventarioSalida]
    valorizacion_total: Dinero


class ResumenVentasSalida(Salida):
    codigo_barras: str
    nombre: str
    categoria: str
    unidades: Cantidad
    subtotal: Dinero
    iva: Dinero
    total: Dinero
    utilidad: Dinero = Field(description="Subtotal sin IVA menos el costo")


class VentasSalida(Salida):
    productos: list[ResumenVentasSalida]
    categorias: list[ResumenVentasSalida]
    totales: ResumenVentasSalida


class CierreResumenSalida(CierreSalida):
    cajero: str


class InformeCierreSalida(Salida):
    cajero: str
    fecha_apertura: datetime
    monto_inicial: Dinero
    ventas_por_medio: dict[str, Dinero]
    movimientos: list[MovimientoCajaSalida]
    cierre: CierreSalida


class ClienteFrecuenteSalida(Salida):
    identificacion: str
    nombre: str
    compras: int
    ticket_promedio: Dinero
    total: Dinero
