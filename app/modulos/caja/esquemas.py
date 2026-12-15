"""Datos de entrada y salida de los servicios de Caja."""
from datetime import datetime
from decimal import Decimal
from typing import Literal

from pydantic import Field, field_validator

from app.comun.esquemas import Dinero, Entrada, Salida

DENOMINACIONES = tuple(
    Decimal(d)
    for d in ("100", "50", "20", "10", "5", "2", "1", "0.50", "0.25", "0.10", "0.05", "0.01")
)


class AperturaEntrada(Entrada):
    monto_inicial: Dinero = Field(ge=0, description="Efectivo inicial para dar cambio", examples=[50])


class CajaSalida(Salida):
    """No incluye el saldo esperado: el cajero debe contar antes de conocerlo (RF-14)."""

    id_caja: int
    id_usuario: int
    fecha_apertura: datetime
    monto_inicial: Dinero
    estado: str


class MovimientoCajaEntrada(Entrada):
    tipo: Literal["INGRESO", "RETIRO"]
    monto: Dinero = Field(gt=0, examples=[10])
    justificacion: str = Field(min_length=5, max_length=200, examples=["Pago de envío"])


class MovimientoCajaSalida(Salida):
    id_movimiento: int
    fecha: datetime
    tipo: str
    medio: str
    monto: Dinero
    justificacion: str


class ConteoDenominacion(Entrada):
    denominacion: Dinero = Field(examples=[20])
    cantidad: int = Field(ge=0, le=100_000, examples=[3])

    @field_validator("denominacion")
    @classmethod
    def _existe(cls, valor):
        if valor not in DENOMINACIONES:
            raise ValueError("No es una denominación de billete o moneda en USD.")
        return valor


class CierreEntrada(Entrada):
    efectivo: list[ConteoDenominacion] = Field(
        max_length=50, description="Conteo físico por billete y moneda. Lista vacía si no hay efectivo"
    )
    total_tarjeta: Dinero = Field(ge=0, description="Suma de los comprobantes de tarjeta", examples=[0])
    total_transferencia: Dinero = Field(
        ge=0, description="Suma de los comprobantes de transferencia", examples=[0]
    )


class CierreSalida(Salida):
    id_cierre: int
    id_caja: int
    fecha_cierre: datetime
    efectivo_contado: Dinero
    efectivo_esperado: Dinero
    diferencia_efectivo: Dinero
    tarjeta_contado: Dinero
    tarjeta_esperado: Dinero
    diferencia_tarjeta: Dinero
    transferencia_contado: Dinero
    transferencia_esperado: Dinero
    diferencia_transferencia: Dinero
    total_contado: Dinero
    diferencia: Dinero
    resultado: str
