"""Entidades del módulo de Ventas."""
from dataclasses import dataclass, field
from decimal import Decimal

from app.comun.repositorio import NO_COLUMNA
from app.comun.utilidades import redondear


@dataclass
class Promocion:
    nombre: str
    tipo: str
    fecha_inicio: str
    fecha_fin: str
    porcentaje: Decimal | None = None
    lleva: int | None = None
    paga: int | None = None
    id_producto: int | None = None
    id_categoria: int | None = None
    estado: str = "ACTIVO"
    id_promocion: int | None = None

    def descuento(self, cantidad: Decimal, precio: Decimal) -> Decimal:
        """Calcula el descuento de la promoción para una línea de venta.

        >>> from decimal import Decimal
        >>> tres_por_dos = Promocion("3x2", "CANTIDAD", "2026-01-01", "2026-12-31", lleva=3, paga=2)
        >>> tres_por_dos.descuento(Decimal("7"), Decimal("2.00"))
        Decimal('4.00')
        >>> tres_por_dos.descuento(Decimal("2"), Decimal("2.00"))
        Decimal('0.00')
        >>> diez = Promocion("10 %", "PORCENTAJE", "2026-01-01", "2026-12-31", porcentaje=Decimal("10"))
        >>> diez.descuento(Decimal("3"), Decimal("1.15"))
        Decimal('0.35')
        """
        if self.tipo == "PORCENTAJE":
            return redondear(cantidad * precio * self.porcentaje / 100)
        grupos = int(cantidad) // self.lleva
        return redondear(grupos * (self.lleva - self.paga) * precio)


@dataclass
class DetalleVenta:
    id_producto: int
    cantidad: Decimal
    precio_unitario: Decimal
    descuento: Decimal
    porcentaje_iva: Decimal
    subtotal: Decimal
    iva: Decimal
    total: Decimal
    costo_unitario: Decimal
    id_promocion: int | None = None
    id_venta: int | None = None
    id_detalle_venta: int | None = None
    codigo_barras: str = field(default="", metadata=NO_COLUMNA)
    producto: str = field(default="", metadata=NO_COLUMNA)


@dataclass
class Pago:
    metodo: str
    monto: Decimal
    referencia: str | None = None
    id_venta: int | None = None
    id_pago: int | None = None


@dataclass
class Comprobante:
    id_venta: int
    numero_secuencial: int
    fecha_emision: str
    tipo: str
    contenido: str
    id_comprobante: int | None = None


@dataclass
class Venta:
    id_usuario: int
    id_caja: int
    fecha_hora: str
    subtotal: Decimal
    descuento: Decimal
    iva: Decimal
    total: Decimal
    vuelto: Decimal = Decimal("0")
    estado: str = "CONFIRMADA"
    id_cliente: int | None = None
    id_venta: int | None = None
    detalles: list[DetalleVenta] = field(default_factory=list, metadata=NO_COLUMNA)
    pagos: list[Pago] = field(default_factory=list, metadata=NO_COLUMNA)
    numero_secuencial: int | None = field(default=None, metadata=NO_COLUMNA)
    tipo_comprobante: str | None = field(default=None, metadata=NO_COLUMNA)
