"""Resultados de los reportes. No tienen tablas propias: se calculan con los demás módulos."""
from dataclasses import dataclass, field
from decimal import Decimal


@dataclass
class ItemInventario:
    codigo_barras: str
    producto: str
    categoria: str
    estados: list[str]
    cantidad: Decimal
    costo_unitario: Decimal
    precio_venta: Decimal
    valorizacion: Decimal
    proxima_caducidad: str | None


@dataclass
class ReporteInventario:
    items: list[ItemInventario]
    valorizacion_total: Decimal


@dataclass
class ResumenVentas:
    nombre: str
    categoria: str = ""
    codigo_barras: str = ""
    unidades: Decimal = Decimal("0")
    subtotal: Decimal = Decimal("0")
    iva: Decimal = Decimal("0")
    total: Decimal = Decimal("0")
    utilidad: Decimal = Decimal("0")

    def sumar(self, linea) -> None:
        self.unidades += linea["cantidad"]
        self.subtotal += linea["subtotal"]
        self.iva += linea["iva"]
        self.total += linea["total"]
        self.utilidad += linea["utilidad"]


@dataclass
class ReporteVentas:
    productos: list[ResumenVentas]
    categorias: list[ResumenVentas]
    totales: ResumenVentas


@dataclass
class InformeCierre:
    cierre: object
    cajero: str
    fecha_apertura: str
    monto_inicial: Decimal
    ventas_por_medio: dict[str, Decimal]
    movimientos: list = field(default_factory=list)


@dataclass
class ClienteFrecuente:
    identificacion: str
    nombre: str
    compras: int
    ticket_promedio: Decimal
    total: Decimal
