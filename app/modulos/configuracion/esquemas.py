"""Datos de entrada y salida de los servicios de Configuración."""
from datetime import datetime
from typing import Annotated, Literal

from pydantic import Field, StringConstraints, field_validator

from app.comun.esquemas import Cantidad, Dinero, Entrada, Estado, Paginacion, RangoFechas, Salida
from app.comun.utilidades import cedula_valida, ean13_valido, es_numerico, ruc_valido

Rol = Literal["ADMINISTRADOR", "CAJERO", "BODEGUERO"]
UnidadMedida = Literal["UNIDAD", "KILOGRAMO", "LITRO"]
TarifaIva = Literal["GENERAL", "CERO"]
NombreUsuario = Annotated[str, Field(pattern=r"^[A-Za-z0-9._-]{4,30}$", examples=["cajero1"])]
Contrasena = Annotated[
    str,
    StringConstraints(strip_whitespace=False),
    Field(min_length=8, max_length=100, examples=["Clave.Segura1"]),
]


class Credenciales(Entrada):
    # Las contraseñas no se recortan: un espacio puede ser parte de la clave.
    model_config = {"extra": "forbid", "str_strip_whitespace": False}

    nombre_usuario: str = Field(max_length=30, examples=["admin"])
    contrasena: str = Field(max_length=100, examples=["Admin.2026"])


class SesionSalida(Salida):
    token: str
    tipo: str = "Bearer"
    nombre_usuario: str
    rol: str


class _UsuarioBase(Entrada):
    nombres: str = Field(min_length=3, max_length=120, examples=["Ana Pérez"])
    cedula: str = Field(examples=["0100000009"])
    nombre_usuario: NombreUsuario
    rol: Rol

    @field_validator("cedula")
    @classmethod
    def _cedula(cls, valor):
        if not cedula_valida(valor):
            raise ValueError("La cédula no es válida.")
        return valor


class UsuarioCrear(_UsuarioBase):
    contrasena: Contrasena


class UsuarioEditar(_UsuarioBase):
    contrasena: Contrasena | None = Field(None, description="Solo si se desea cambiarla")


class UsuarioSalida(Salida):
    id_usuario: int
    nombres: str
    cedula: str
    nombre_usuario: str
    rol: str
    estado: str


class CategoriaEntrada(Entrada):
    nombre: str = Field(min_length=2, max_length=60, examples=["Lácteos"])
    descripcion: str = Field("", max_length=200)


class CategoriaSalida(Salida):
    id_categoria: int
    nombre: str
    descripcion: str


class ProductoEntrada(Entrada):
    codigo_barras: str = Field(
        description="EAN-13 o SKU interno", pattern=r"^[A-Za-z0-9-]{1,30}$", examples=["7860000000010"]
    )
    nombre: str = Field(min_length=2, max_length=120, examples=["Leche entera 1 L"])
    id_categoria: int
    unidad_medida: UnidadMedida
    costo_unitario: Dinero = Field(ge=0, description="Costo sin impuestos", examples=[0.80])
    precio_venta: Dinero = Field(gt=0, description="PVP final, con IVA incluido", examples=[1.10])
    tarifa_iva: TarifaIva = Field(description="GENERAL usa el porcentaje de los parámetros")
    stock_minimo: Cantidad = Field(ge=0, examples=[10])
    perecible: bool

    @field_validator("codigo_barras")
    @classmethod
    def _codigo(cls, valor):
        if es_numerico(valor, 13) and not ean13_valido(valor):
            raise ValueError("El dígito verificador del código EAN-13 no es correcto.")
        return valor


class ProductoFiltros(Paginacion):
    texto: str | None = Field(None, description="Parte del nombre o del código")
    id_categoria: int | None = None
    estado: Estado | None = None


class ProductoSalida(Salida):
    id_producto: int
    codigo_barras: str
    nombre: str
    id_categoria: int
    categoria: str
    unidad_medida: str
    costo_unitario: Dinero
    precio_venta: Dinero
    tarifa_iva: str
    stock_actual: Cantidad
    stock_minimo: Cantidad
    bajo_stock: bool
    perecible: bool
    estado: str


class ParametroEntrada(Entrada):
    nombre_comercial: str = Field(min_length=2, max_length=120)
    razon_social: str = Field(min_length=2, max_length=200)
    ruc: str = Field(examples=["0190000001001"])
    direccion: str = Field(min_length=3, max_length=200)
    porcentaje_iva: Dinero = Field(ge=0, le=100, examples=[15])
    moneda: Literal["USD"] = "USD"
    monto_max_consumidor_final: Dinero = Field(gt=0, examples=[50])
    secuencial_inicial: int = Field(ge=1, le=999_999_999, examples=[1])

    @field_validator("ruc")
    @classmethod
    def _ruc(cls, valor):
        if not ruc_valido(valor):
            raise ValueError("El RUC no es válido: debe tener 13 dígitos.")
        return valor


class ParametroSalida(Salida):
    nombre_comercial: str
    razon_social: str
    ruc: str
    direccion: str
    porcentaje_iva: Dinero
    moneda: str
    monto_max_consumidor_final: Dinero
    secuencial_inicial: int


class AuditoriaFiltros(Paginacion, RangoFechas):
    operacion: str | None = Field(None, description="Por ejemplo AJUSTE_INVENTARIO")


class AuditoriaSalida(Salida):
    id_auditoria: int
    id_usuario: int
    nombre_usuario: str
    operacion: str
    fecha_hora: datetime
    descripcion: str
