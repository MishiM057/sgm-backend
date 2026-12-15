"""Entidades del módulo de Caja."""
from dataclasses import dataclass, field
from decimal import Decimal

from app.comun.repositorio import NO_COLUMNA


@dataclass
class Caja:
    id_usuario: int
    fecha_apertura: str
    monto_inicial: Decimal
    estado: str = "ABIERTA"
    id_caja: int | None = None


@dataclass
class MovimientoCaja:
    id_caja: int
    id_usuario: int
    fecha: str
    tipo: str
    medio: str
    monto: Decimal
    justificacion: str
    id_movimiento: int | None = None

    @property
    def efecto(self) -> Decimal:
        """Valor con signo: las anulaciones y los retiros restan."""
        return -self.monto if self.tipo in ("ANULACION", "RETIRO") else self.monto


@dataclass
class CierreCaja:
    id_caja: int
    id_usuario: int
    fecha_cierre: str
    conteo_efectivo: str
    efectivo_contado: Decimal
    tarjeta_contado: Decimal
    transferencia_contado: Decimal
    efectivo_esperado: Decimal
    tarjeta_esperado: Decimal
    transferencia_esperado: Decimal
    total_contado: Decimal
    diferencia: Decimal
    resultado: str
    id_cierre: int | None = None
    cajero: str = field(default="", metadata=NO_COLUMNA)

    @property
    def diferencia_efectivo(self) -> Decimal:
        return self.efectivo_contado - self.efectivo_esperado

    @property
    def diferencia_tarjeta(self) -> Decimal:
        return self.tarjeta_contado - self.tarjeta_esperado

    @property
    def diferencia_transferencia(self) -> Decimal:
        return self.transferencia_contado - self.transferencia_esperado
