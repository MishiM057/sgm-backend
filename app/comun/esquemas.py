"""Tipos y esquemas Pydantic compartidos por todos los módulos."""
from datetime import date
from decimal import Decimal
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, PlainSerializer, model_validator

_a_numero = PlainSerializer(float, return_type=float, when_used="json")

# Dinero: USD con dos decimales (restricción 2.4 de la SRS).
Dinero = Annotated[Decimal, Field(max_digits=12, decimal_places=2), _a_numero]
# Cantidades: hasta tres decimales para productos por kilogramo o litro.
Cantidad = Annotated[Decimal, Field(max_digits=12, decimal_places=3), _a_numero]
Estado = Literal["ACTIVO", "INACTIVO"]
Telefono = Annotated[str, Field(pattern=r"^\+?[0-9]{7,15}$", examples=["0991234567"])]
Correo = Annotated[
    str, Field(max_length=120, pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$", examples=["correo@ejemplo.com"])
]


class Entrada(BaseModel):
    """Datos que llegan del cliente: se recortan espacios y se rechazan campos extra."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class Salida(BaseModel):
    """Datos que devuelve la API, construidos a partir de las entidades del modelo."""

    model_config = ConfigDict(from_attributes=True)


class Paginacion(Entrada):
    limite: int = Field(100, ge=1, le=500, description="Máximo de registros a devolver")
    desplazamiento: int = Field(0, ge=0, le=10**9, description="Registros que se omiten")


class RangoFechas(Entrada):
    desde: date | None = Field(None, description="Fecha inicial, AAAA-MM-DD")
    hasta: date | None = Field(None, description="Fecha final incluida, AAAA-MM-DD")

    @model_validator(mode="after")
    def _ordenado(self):
        if self.desde and self.hasta and self.desde > self.hasta:
            raise ValueError("La fecha inicial no puede ser posterior a la fecha final.")
        return self


class CambioEstado(Entrada):
    estado: Estado


class ErrorRest(BaseModel):
    """Equivalente a response.ErrorRest de la Figura 1 de la guía."""

    codigo: int
    mensaje: str
    campo: str | None = None


class Mensaje(Salida):
    mensaje: str
