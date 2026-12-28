"""T02.04 - Utilidades: pruebas directas, sin API ni base de datos."""
from decimal import Decimal

import pytest

from app.comun.errores import DatoInvalido
from app.comun.utilidades import (
    cedula_valida, ean13_valido, es_numerico, redondear,
    ruc_valido, validar_cantidad,
)


@pytest.mark.parametrize("entrada, esperado", [
    ("10.005", "10.01"),
    ("10.004", "10.00"),
    ("-1.235", "-1.24"),
    ("0", "0.00"),
])
def test_redondeo_monetario(entrada, esperado):
    resultado = redondear(Decimal(entrada))
    assert resultado == Decimal(esperado)
    assert resultado.as_tuple().exponent == -2


@pytest.mark.parametrize("texto, largo, esperado", [
    ("0123", 4, True),
    ("123", 4, False),
    ("12a3", 4, False),
    ("１２３４", 4, False),
])
def test_numerico_exige_longitud_y_digitos_ascii(texto, largo, esperado):
    assert es_numerico(texto, largo) is esperado


@pytest.mark.parametrize("cedula, esperado", [
    ("0100000009", True),  # Identificador ficticio de las pruebas del proyecto
    ("0100000008", False), # Mismo número, dígito verificador alterado
    ("010000000", False),
    ("9900000009", False), # Provincia inválida
    ("0160000000", False), # Tercer dígito inválido
    ("0100A00009", False),
])
def test_validar_cedula(cedula, esperado):
    assert cedula_valida(cedula) is esperado


@pytest.mark.parametrize("ruc, esperado", [
    ("0100000009001", True),
    ("0100000008001", False),
    ("0100000009000", False),
    ("0190000001001", True),  # Solo estructura de sociedad, no registro del SRI
    ("9960000001001", False),
    ("0180000001001", False),
    ("0190000001", False),
])
def test_validar_ruc(ruc, esperado):
    assert ruc_valido(ruc) is esperado


@pytest.mark.parametrize("codigo, esperado", [
    ("4006381333931", True),
    ("4006381333932", False),
    ("400638133393", False),
    ("A006381333931", False),
])
def test_validar_ean13(codigo, esperado):
    assert ean13_valido(codigo) is esperado


@pytest.mark.parametrize("cantidad, unidad", [
    ("3", "UNIDAD"),
    ("3.000", "UNIDAD"),
    ("0.25", "KILOGRAMO"),
    ("1.75", "LITRO"),
])
def test_cantidad_permitida(cantidad, unidad):
    assert validar_cantidad(Decimal(cantidad), unidad, "Arroz") is None


def test_unidad_rechaza_cantidad_fraccionaria():
    with pytest.raises(DatoInvalido) as error:
        validar_cantidad(Decimal("2.5"), "UNIDAD", "Botella")
    assert error.value.campo == "cantidad"
    assert "Botella" in error.value.mensaje
    assert error.value.estado == 422
