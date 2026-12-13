"""Fecha y hora, redondeo y validaciones de identificación."""
from datetime import datetime
from decimal import ROUND_HALF_UP, Decimal

from app.comun.errores import DatoInvalido

CENTAVO = Decimal("0.01")


def ahora() -> str:
    return datetime.now().isoformat(timespec="seconds")


def redondear(valor: Decimal) -> Decimal:
    return valor.quantize(CENTAVO, rounding=ROUND_HALF_UP)


def es_numerico(texto: str, largo: int) -> bool:
    return len(texto) == largo and texto.isascii() and texto.isdigit()


def cedula_valida(cedula: str) -> bool:
    """Cédula ecuatoriana: provincia, tercer dígito y dígito verificador (módulo 10)."""
    if not es_numerico(cedula, 10):
        return False
    if not (1 <= int(cedula[:2]) <= 24 or cedula[:2] == "30") or int(cedula[2]) > 5:
        return False
    suma = 0
    for posicion, digito in enumerate(cedula[:9]):
        valor = int(digito) * (2 if posicion % 2 == 0 else 1)
        suma += valor - 9 if valor > 9 else valor
    return (10 - suma % 10) % 10 == int(cedula[9])


def ruc_valido(ruc: str) -> bool:
    """RUC de 13 dígitos. Para personas naturales se valida además la cédula.

    En sociedades solo se revisa la estructura: comprobar que el RUC existe
    requiere consultar al SRI, lo que está fuera del alcance.
    """
    if not es_numerico(ruc, 13) or ruc[10:] == "000":
        return False
    if int(ruc[2]) <= 5:
        return cedula_valida(ruc[:10])
    return (1 <= int(ruc[:2]) <= 24 or ruc[:2] == "30") and ruc[2] in "69"


def ean13_valido(codigo: str) -> bool:
    if not es_numerico(codigo, 13):
        return False
    suma = sum(int(d) * (3 if i % 2 else 1) for i, d in enumerate(codigo[:12]))
    return (10 - suma % 10) % 10 == int(codigo[12])


def validar_cantidad(cantidad: Decimal, unidad_medida: str, producto: str) -> None:
    if unidad_medida == "UNIDAD" and cantidad != cantidad.to_integral_value():
        raise DatoInvalido(f"'{producto}' se maneja por unidades enteras.", "cantidad")
