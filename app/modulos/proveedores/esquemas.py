"""Datos de entrada y salida de los servicios de Proveedores."""
from datetime import datetime
from typing import Literal

from pydantic import Field, field_validator

from app.comun.esquemas import (
    Cantidad,
    Correo,
    Dinero,
    Entrada,
    Paginacion,
    RangoFechas,
    Salida,
    Telefono,
)
from app.comun.utilidades import ruc_valido

EstadoOrden = Literal["PENDIENTE", "RECIBIDO_PARCIAL", "RECIBIDO_TOTAL", "ANULADO"]


class ProveedorEntrada(Entrada):
    ruc: str = Field(examples=["0190000002001"])
    razon_social: str = Field(min_length=2, max_length=200)
    nombre_comercial: str = Field(min_length=2, max_length=120)
    telefono: Telefono
    correo: Correo
    direccion: str = Field(min_length=3, max_length=200)
    plazo_credito_dias: int = Field(ge=0, le=365, examples=[15])

    @field_validator("ruc")
    @classmethod
    def _ruc(cls, valor):
        if not ruc_valido(valor):
            raise ValueError("El RUC no es válido: debe tener 13 dígitos.")
        return valor


class ProveedorFiltros(Paginacion):
    texto: str | None = Field(None, description="Parte del nombre o del RUC")


class ProveedorSalida(Salida):
    id_proveedor: int
    ruc: str
    razon_social: str
    nombre_comercial: str
    telefono: str
    correo: str
    direccion: str
    plazo_credito_dias: int


class DetalleOrdenEntrada(Entrada):
    id_producto: int
    cantidad: Cantidad = Field(gt=0, examples=[20])
    costo_unitario: Dinero = Field(ge=0, description="Costo acordado", examples=[0.80])


class OrdenEntrada(Entrada):
    id_proveedor: int
    detalles: list[DetalleOrdenEntrada] = Field(min_length=1, max_length=200)


class OrdenFiltros(Paginacion, RangoFechas):
    id_proveedor: int | None = None
    estado: EstadoOrden | None = None


class DetalleOrdenSalida(Salida):
    id_producto: int
    producto: str
    cantidad_solicitada: Cantidad
    cantidad_recibida: Cantidad
    cantidad_pendiente: Cantidad
    costo_unitario: Dinero


class OrdenSalida(Salida):
    id_orden: int
    id_proveedor: int
    proveedor: str
    id_usuario: int
    fecha: datetime
    estado: str
    total: Dinero
    detalles: list[DetalleOrdenSalida]
