"""Entidades del módulo de Inventario."""
from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal

from app.comun.repositorio import NO_COLUMNA


@dataclass
class Lote:
    id_producto: int
    id_recepcion: int
    fecha_recepcion: str
    cantidad: Decimal
    cantidad_disponible: Decimal
    costo_unitario: Decimal
    ubicacion: str
    fecha_caducidad: str | None = None
    id_lote: int | None = None
    producto: str = field(default="", metadata=NO_COLUMNA)

    @property
    def caducado(self) -> bool:
        return self.fecha_caducidad is not None and self.fecha_caducidad < date.today().isoformat()


@dataclass
class Recepcion:
    id_proveedor: int
    id_usuario: int
    fecha: str
    cantidad_recibida: Decimal
    id_orden: int | None = None
    numero_factura: str | None = None
    id_recepcion: int | None = None
    lotes: list[Lote] = field(default_factory=list, metadata=NO_COLUMNA)


@dataclass
class MovimientoInventario:
    id_producto: int
    id_usuario: int
    id_lote: int
    tipo: str
    cantidad: Decimal
    fecha: str
    motivo: str
    id_venta: int | None = None
    id_movimiento: int | None = None
    producto: str = field(default="", metadata=NO_COLUMNA)
