"""Pruebas de RF-12 y RF-14. RF-13 se prueba junto con las ventas."""
import pytest


def conteo(*pares, tarjeta=0, transferencia=0):
    efectivo = [{"denominacion": d, "cantidad": c} for d, c in pares]
    return {"efectivo": efectivo, "total_tarjeta": tarjeta, "total_transferencia": transferencia}


def abrir(api, monto=150):
    return api.ok("POST", "/cajas/apertura", "cajero", {"monto_inicial": monto})[0]


def test_rf12_apertura_unica_por_cajero(api):
    api.error(409, "GET", "/cajas/actual", "cajero")
    caja = abrir(api, 50)
    assert caja["estado"] == "ABIERTA" and caja["monto_inicial"] == 50
    api.error(409, "POST", "/cajas/apertura", "cajero", {"monto_inicial": 10})
    api.error(403, "POST", "/cajas/apertura", "bodega", {"monto_inicial": 10})


def test_rf12_movimientos_con_justificacion(api):
    abrir(api, 50)
    retiro = {"tipo": "RETIRO", "monto": 20, "justificacion": "Pago de envío"}
    sin_motivo = api.error(422, "POST", "/cajas/actual/movimientos", "cajero", retiro | {"justificacion": ""})
    assert sin_motivo["campo"] == "justificacion"
    api.error(409, "POST", "/cajas/actual/movimientos", "cajero", retiro | {"monto": 50.01})
    api.ok("POST", "/cajas/actual/movimientos", "cajero", retiro)
    ingreso = {"tipo": "INGRESO", "monto": 5.5, "justificacion": "Cambio en monedas"}
    api.ok("POST", "/cajas/actual/movimientos", "cajero", ingreso)

    api.ok("POST", "/cajas/actual/arqueo", "cajero")
    cierre = api.ok("POST", "/cajas/actual/cierre", "cajero", conteo((20, 1), (10, 1), (5, 1), (0.5, 1)))[0]
    assert cierre["efectivo_esperado"] == 35.5 and cierre["resultado"] == "CUADRADO"


@pytest.mark.parametrize(
    "billetes, diferencia, resultado",
    [
        (((20, 7), (5, 1)), -5.0, "FALTANTE"),  # Ejemplo de la SRS: 145 contados frente a 150
        (((50, 3),), 0.0, "CUADRADO"),
        (((50, 3), (0.25, 1)), 0.25, "SOBRANTE"),
    ],
)
def test_rf14_resultado_del_arqueo(api, billetes, diferencia, resultado):
    abrir(api, 150)
    api.ok("POST", "/cajas/actual/arqueo", "cajero")
    cierre = api.ok("POST", "/cajas/actual/cierre", "cajero", conteo(*billetes))[0]
    assert (cierre["diferencia"], cierre["resultado"]) == (diferencia, resultado)
    api.error(409, "GET", "/cajas/actual", "cajero")  # El turno quedó cerrado
    abrir(api, 20)  # Y se puede iniciar uno nuevo


def test_rf14_estados_de_la_caja(api):
    abrir(api)
    api.error(409, "POST", "/cajas/actual/cierre", "cajero", conteo((50, 3)))  # Falta iniciar el arqueo
    en_arqueo = api.ok("POST", "/cajas/actual/arqueo", "cajero")[0]
    assert en_arqueo["estado"] == "EN_ARQUEO"
    assert not any("esperado" in campo for campo in en_arqueo)  # El conteo es a ciegas
    ingreso = {"tipo": "INGRESO", "monto": 1, "justificacion": "No permitido"}
    api.error(409, "POST", "/cajas/actual/movimientos", "cajero", ingreso)
    assert api.ok("DELETE", "/cajas/actual/arqueo", "cajero")[0]["estado"] == "ABIERTA"
    api.error(409, "DELETE", "/cajas/actual/arqueo", "cajero")


def test_rf14_denominacion_inexistente(api):
    abrir(api)
    api.ok("POST", "/cajas/actual/arqueo", "cajero")
    api.error(422, "POST", "/cajas/actual/cierre", "cajero", conteo((3, 1)))
