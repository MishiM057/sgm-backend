"""Datos de entrada y salida de los servicios de Clientes."""
import re
from datetime import datetime
from typing import Literal

from pydantic import Field, model_validator

from app.comun.esquemas import Correo, Dinero, Entrada, Paginacion, Salida, Telefono
from app.comun.utilidades import cedula_valida, ruc_valido


class ClienteEntrada(Entrada):
    tipo_identificacion: Literal["CEDULA", "RUC", "PASAPORTE"]
    identificacion: str = Field(min_length=5, max_length=20, examples=["0100000041"])
    nombre: str = Field(min_length=2, max_length=200, description="Nombres y apellidos o razón social")
    direccion: str = Field(min_length=3, max_length=200)
    telefono: Telefono
    correo: Correo

    @model_validator(mode="after")
    def _identificacion(self):
        tipo, numero = self.tipo_identificacion, self.identificacion
        if tipo == "CEDULA" and not cedula_valida(numero):
            raise ValueError("La cédula no es válida: revise los 10 dígitos y el dígito verificador.")
        if tipo == "RUC" and not ruc_valido(numero):
            raise ValueError("El RUC no es válido: debe tener 13 dígitos.")
        if tipo == "PASAPORTE" and not re.fullmatch(r"[A-Za-z0-9]{5,20}", numero):
            raise ValueError("El pasaporte solo admite letras y números.")
        return self


class ClienteFiltros(Paginacion):
    texto: str | None = Field(None, description="Parte del nombre o de la identificación")


class ClienteSalida(Salida):
    id_cliente: int
    tipo_identificacion: str
    identificacion: str
    nombre: str
    direccion: str
    telefono: str
    correo: str


class CompraSalida(Salida):
    id_venta: int
    fecha_hora: datetime
    tipo: str
    numero_secuencial: int
    total: Dinero


class FichaSalida(Salida):
    cliente: ClienteSalida
    cantidad_compras: int
    total_acumulado: Dinero
    ultima_visita: datetime | None
    categorias_frecuentes: list[str]
    compras: list[CompraSalida]
