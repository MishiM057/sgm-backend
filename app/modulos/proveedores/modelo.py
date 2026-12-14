"""Entidades del módulo de Proveedores."""
from dataclasses import dataclass, field
from decimal import Decimal

from app.comun.repositorio import NO_COLUMNA


@dataclass
class Proveedor:
    ruc: str
    razon_social: str
    nombre_comercial: str
    telefono: str
    correo: str
    direccion: str
    plazo_credito_dias: int
    id_proveedor: int | None = None


@dataclass
class DetalleOrdenCompra:
    id_producto: int
    cantidad_solicitada: Decimal
    costo_unitario: Decimal
    cantidad_recibida: Decimal = Decimal("0")
    id_orden: int | None = None
    id_detalle_orden: int | None = None
    producto: str = field(default="", metadata=NO_COLUMNA)

    @property
    def cantidad_pendiente(self) -> Decimal:
        return self.cantidad_solicitada - self.cantidad_recibida


@dataclass
class OrdenCompra:
    id_proveedor: int
    id_usuario: int
    fecha: str
    total: Decimal
    estado: str = "PENDIENTE"
    id_orden: int | None = None
    proveedor: str = field(default="", metadata=NO_COLUMNA)
    detalles: list[DetalleOrdenCompra] = field(default_factory=list, metadata=NO_COLUMNA)
