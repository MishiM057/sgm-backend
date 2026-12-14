"""Datos de entrada y salida de los servicios de Inventario."""
from datetime import date, datetime
from typing import Literal

from pydantic import Field, model_validator

from app.comun.esquemas import Cantidad, Dinero, Entrada, Paginacion, RangoFechas, Salida
from app.modulos.configuracion.esquemas import Credenciales

TipoMovimiento = Literal["RECEPCION", "VENTA", "MERMA", "DANO", "ANULACION_VENTA"]


class ItemRecepcion(Entrada):
    id_producto: int
    cantidad: Cantidad = Field(gt=0, examples=[20])
    costo_unitario: Dinero = Field(ge=0, description="Costo real de la factura", examples=[0.80])
    ubicacion: str = Field(min_length=1, max_length=60, examples=["Percha 3"])
    fecha_caducidad: date | None = Field(None, description="Obligatoria en productos perecibles")


class RecepcionEntrada(Entrada):
    """Se asocia a una orden de compra o a la factura de un proveedor."""

    id_orden: int | None = None
    id_proveedor: int | None = Field(None, description="Obligatorio si no hay orden de compra")
    numero_factura: str | None = Field(None, min_length=1, max_length=30)
    items: list[ItemRecepcion] = Field(min_length=1, max_length=200)

    @model_validator(mode="after")
    def _origen(self):
        if self.id_orden is None and (self.id_proveedor is None or self.numero_factura is None):
            raise ValueError("Indique una orden de compra, o el proveedor y el número de factura.")
        return self


class LoteSalida(Salida):
    id_lote: int
    id_producto: int
    producto: str
    id_recepcion: int
    fecha_recepcion: date
    fecha_caducidad: date | None
    caducado: bool
    cantidad: Cantidad
    cantidad_disponible: Cantidad
    costo_unitario: Dinero
    ubicacion: str


class RecepcionSalida(Salida):
    id_recepcion: int
    id_orden: int | None
    id_proveedor: int
    numero_factura: str | None
    id_usuario: int
    fecha: datetime
    cantidad_recibida: Cantidad
    lotes: list[LoteSalida]


class LoteFiltros(Entrada):
    id_producto: int | None = None
    caduca_hasta: date | None = Field(None, description="Lotes que caducan hasta esta fecha")


class AjusteEntrada(Entrada):
    id_producto: int
    tipo: Literal["MERMA", "DANO"]
    cantidad: Cantidad = Field(gt=0, description="Cantidad que sale del inventario", examples=[2])
    motivo: str = Field(min_length=5, max_length=200, examples=["Envase roto en percha"])
    autorizacion: Credenciales | None = Field(
        None, description="Credenciales de un Administrador, si quien ajusta no lo es"
    )


class MovimientoFiltros(Paginacion, RangoFechas):
    id_producto: int | None = None
    tipo: TipoMovimiento | None = None


class MovimientoSalida(Salida):
    id_movimiento: int
    id_producto: int
    producto: str
    id_lote: int
    id_usuario: int
    tipo: str
    cantidad: Cantidad
    fecha: datetime
    motivo: str
    id_venta: int | None


class ItemEtiqueta(Entrada):
    id_producto: int
    copias: int = Field(1, ge=1, le=200)


class EtiquetasEntrada(Entrada):
    items: list[ItemEtiqueta] = Field(min_length=1, max_length=50)
