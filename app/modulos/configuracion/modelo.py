"""Entidades del módulo de Configuración."""
from dataclasses import dataclass, field
from decimal import Decimal

from app.comun.repositorio import NO_COLUMNA


@dataclass
class Usuario:
    nombres: str
    cedula: str
    nombre_usuario: str
    contrasena_hash: str
    rol: str
    estado: str = "ACTIVO"
    version_token: int = 1
    id_usuario: int | None = None


@dataclass
class Auditoria:
    id_usuario: int
    operacion: str
    fecha_hora: str
    descripcion: str
    id_auditoria: int | None = None
    nombre_usuario: str = field(default="", metadata=NO_COLUMNA)


@dataclass
class Categoria:
    nombre: str
    descripcion: str = ""
    id_categoria: int | None = None


@dataclass
class Producto:
    id_categoria: int
    codigo_barras: str
    nombre: str
    unidad_medida: str
    costo_unitario: Decimal
    precio_venta: Decimal
    tarifa_iva: str
    stock_minimo: Decimal
    perecible: bool
    stock_actual: Decimal = Decimal("0")
    estado: str = "ACTIVO"
    id_producto: int | None = None
    categoria: str = field(default="", metadata=NO_COLUMNA)

    @property
    def bajo_stock(self) -> bool:
        return self.stock_actual <= self.stock_minimo

    def porcentaje_iva(self, vigente: Decimal) -> Decimal:
        """La tarifa GENERAL usa siempre el porcentaje configurado en los parámetros."""
        return vigente if self.tarifa_iva == "GENERAL" else Decimal("0")


@dataclass
class Parametro:
    nombre_comercial: str
    razon_social: str
    ruc: str
    direccion: str
    porcentaje_iva: Decimal
    monto_max_consumidor_final: Decimal
    secuencial_inicial: int
    moneda: str = "USD"
    id_parametro: int | None = None
