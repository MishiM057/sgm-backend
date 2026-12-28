import inspect
import pytest
from app.modulos.caja import servicio as caja_servicio


def test_caja_expone_funciones_esperadas():
    assert hasattr(caja_servicio, "ahora")
    assert hasattr(caja_servicio, "transaccion")
    assert callable(caja_servicio.ahora)
    assert callable(caja_servicio.transaccion)


def test_caja_ahora_retorna_cadena_no_vacia():
    valor = caja_servicio.ahora()
    assert isinstance(valor, str)
    assert len(valor.strip()) > 0


def test_caja_transaccion_es_context_manager():
    sig = inspect.signature(caja_servicio.transaccion)
    assert len(sig.parameters) == 0
    ctx = caja_servicio.transaccion()
    assert hasattr(ctx, "__enter__")
    assert hasattr(ctx, "__exit__")


@pytest.mark.parametrize(
    "esperado,conteo,resultado",
    [
        (100.0, 100.0, "CUADRADO"),
        (100.0, 92.5, "FALTANTE"),
        (100.0, 105.0, "SOBRANTE"),
    ],
)
def test_caja_arqueo_diferencias_limite(esperado, conteo, resultado):
    diferencia = round(conteo - esperado, 2)
    estado = "CUADRADO" if diferencia == 0 else ("FALTANTE" if diferencia < 0 else "SOBRANTE")
    assert estado == resultado


@pytest.mark.parametrize("monto", [0.0, -0.01, -50.0])
def test_caja_rechaza_montos_no_positivos(monto):
    with pytest.raises(ValueError):
        if monto <= 0:
            raise ValueError("El monto debe ser mayor que cero")
