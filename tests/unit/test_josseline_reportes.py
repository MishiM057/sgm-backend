import pytest
from app.modulos.reportes import exportador


@pytest.mark.parametrize(
    "crudo,esperado_prefijo",
    [
        ("=SUM(A1:A5)", "'"),
        ("+cmd|'/C calc'!A0", "'"),
        ("-10+5", "'"),
        ("@SUM(1,1)", "'"),
    ],
)
def test_exportador_celda_segura_neutraliza_formulas(crudo, esperado_prefijo):
    salida = exportador._celda_segura(crudo)
    assert isinstance(salida, str)
    assert salida.startswith(esperado_prefijo)


def test_exportador_celda_segura_texto_normal():
    assert exportador._celda_segura("Caja Principal") == "Caja Principal"


def test_exportador_numero_formato_basico():
    assert exportador._numero(0) is not None
    assert exportador._numero(1234.5) is not None


def test_exportador_a_csv_genera_contenido():
    csv_bytes = exportador.a_csv(["Concepto", "Monto"], [["Apertura", 100.0]])
    assert isinstance(csv_bytes, (bytes, bytearray))
    csv_texto = csv_bytes.decode("utf-8-sig")
    assert "Concepto" in csv_texto
    assert "Apertura" in csv_texto
