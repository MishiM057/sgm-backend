"""Entidades del módulo de Clientes."""
from dataclasses import dataclass, field
from decimal import Decimal


@dataclass
class Cliente:
    tipo_identificacion: str
    identificacion: str
    nombre: str
    direccion: str
    telefono: str
    correo: str
    id_cliente: int | None = None


@dataclass
class FichaCliente:
    """Resultado calculado a partir de las ventas; no se guarda en una tabla (RF-16)."""

    cliente: Cliente
    cantidad_compras: int
    total_acumulado: Decimal
    ultima_visita: str | None
    categorias_frecuentes: list[str] = field(default_factory=list)
    compras: list[dict] = field(default_factory=list)
