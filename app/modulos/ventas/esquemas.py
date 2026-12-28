"""Datos de entrada y salida de los servicios de Ventas."""
from datetime import date, datetime
from typing import Literal

from pydantic import Field, model_validator

from app.comun.esquemas import Cantidad, Dinero, Entrada, Paginacion, RangoFechas, Salida
from app.modulos.configuracion.esquemas import Credenciales


class PromocionEntrada(Entrada):
    nombre: str = Field(min_length=3, max_length=100, examples=["Lleva 3 paga 2"])
    tipo: Literal["PORCENTAJE", "CANTIDAD"]
    porcentaje: Dinero | None = Field(None, gt=0, lt=100, description="Solo para PORCENTAJE")
    lleva: int | None = Field(None, ge=2, le=1000, description="Solo para CANTIDAD")
    paga: int | None = Field(None, ge=1, le=1000, description="Solo para CANTIDAD")
    id_producto: int | None = Field(None, description="Producto o categoría, no ambos")
    id_categoria: int | None = None
    fecha_inicio: date
    fecha_fin: date

    @model_validator(mode="after")
    def _coherente(self):
        if self.fecha_inicio > self.fecha_fin:
            raise ValueError("La fecha inicial no puede ser posterior a la fecha final.")
        if (self.id_producto is None) == (self.id_categoria is None):
            raise ValueError("Indique un producto o una categoría, pero no ambos.")
        por_cantidad = self.lleva is not None and self.paga is not None
        if self.tipo == "PORCENTAJE" and (self.porcentaje is None or self.lleva or self.paga):
            raise ValueError("Una promoción PORCENTAJE requiere solo el porcentaje.")
        if self.tipo == "CANTIDAD" and (not por_cantidad or self.porcentaje is not None):
            raise ValueError("Una promoción CANTIDAD requiere solo 'lleva' y 'paga'.")
        if por_cantidad and self.lleva <= self.paga:
            raise ValueError("'lleva' debe ser mayor que 'paga'.")
        return self


class PromocionSalida(Salida):
    id_promocion: int
    nombre: str
    tipo: str
    porcentaje: Dinero | None
    lleva: int | None
    paga: int | None
    id_producto: int | None
    id_categoria: int | None
    fecha_inicio: date
    fecha_fin: date
    estado: str


class ItemVenta(Entrada):
    codigo: str = Field(max_length=30, description="Código de barras o SKU", examples=["7860000000027"])
    cantidad: Cantidad = Field(1, gt=0)
    descuento_manual: Dinero = Field(0, ge=0, description="En USD. Requiere autorización")


class CotizacionEntrada(Entrada):
    """Contenido de la venta activa, antes de cobrar."""

    items: list[ItemVenta] = Field(min_length=1, max_length=300)
    autorizacion: Credenciales | None = Field(
        None, description="Credenciales de un Administrador, si hay descuentos manuales"
    )


class PagoEntrada(Entrada):
    metodo: Literal["EFECTIVO", "TARJETA", "TRANSFERENCIA"]
    monto: Dinero = Field(gt=0, description="Monto entregado", examples=[5])
    referencia: str | None = Field(
        None, min_length=1, max_length=50, description="Lote o comprobante. Obligatoria si no es efectivo"
    )

    @model_validator(mode="after")
    def _referencia(self):
        if self.metodo != "EFECTIVO" and not self.referencia:
            raise ValueError("Indique el número de lote o comprobante del pago.")
        return self


class VentaEntrada(CotizacionEntrada):
    id_cliente: int | None = Field(None, description="Vacío para Consumidor Final")
    tipo_comprobante: Literal["TICKET", "FACTURA"] = "TICKET"
    pagos: list[PagoEntrada] = Field(min_length=1, max_length=10)


class DetalleSalida(Salida):
    id_producto: int
    codigo_barras: str
    producto: str
    cantidad: Cantidad
    precio_unitario: Dinero = Field(description="PVP con IVA incluido")
    descuento: Dinero
    porcentaje_iva: Dinero
    subtotal: Dinero = Field(description="Valor sin IVA, después del descuento")
    iva: Dinero
    total: Dinero
    id_promocion: int | None


class CotizacionSalida(Salida):
    detalles: list[DetalleSalida]
    subtotal: Dinero
    descuento: Dinero
    iva: Dinero
    total: Dinero


class PagoSalida(Salida):
    metodo: str
    monto: Dinero
    referencia: str | None


class VentaSalida(CotizacionSalida):
    id_venta: int
    fecha_hora: datetime
    estado: str
    id_usuario: int
    id_caja: int
    id_cliente: int | None
    tipo_comprobante: str
    numero_secuencial: int
    pagos: list[PagoSalida]
    vuelto: Dinero


class VentaFiltros(Paginacion, RangoFechas):
    id_usuario: int | None = Field(None, description="Cajero. Un cajero solo ve sus propias ventas")
    id_cliente: int | None = None
    estado: Literal["CONFIRMADA", "ANULADA"] | None = None


class AnulacionEntrada(Entrada):
    motivo: str = Field(min_length=5, max_length=200, examples=["Producto equivocado"])


class EmisorSalida(Salida):
    nombre_comercial: str
    razon_social: str
    ruc: str
    direccion: str


class CompradorSalida(Salida):
    identificacion: str
    nombre: str
    direccion: str


class ItemComprobante(Salida):
    codigo: str
    descripcion: str
    cantidad: Cantidad
    precio_unitario: Dinero
    descuento: Dinero
    porcentaje_iva: Dinero
    total: Dinero


class ComprobanteSalida(Salida):
    """Estructura JSON del comprobante (interfaz de software de la SRS)."""

    tipo: str
    numero: str
    fecha_hora: datetime
    estado: str
    cajero: str
    emisor: EmisorSalida
    comprador: CompradorSalida
    items: list[ItemComprobante]
    subtotal_gravado: Dinero
    subtotal_cero: Dinero
    descuento: Dinero
    iva: Dinero
    total: Dinero
    pagos: list[PagoSalida]
    vuelto: Dinero
