"""Pruebas de RF-17, RF-18, RF-19 y RF-20."""
import csv
from datetime import date, timedelta
from decimal import Decimal

import pytest

from app.modulos.reportes.exportador import a_csv
from tests.test_clientes import crear_cliente
from tests.test_ventas import vender

HOY = date.today()


@pytest.fixture
def caja(api):
    return api.ok("POST", "/cajas/apertura", "cajero", {"monto_inicial": 100})[0]


def leer_csv(respuesta):
    assert respuesta.status_code == 200 and respuesta.mimetype == "text/csv"
    return list(csv.reader(respuesta.data.decode("utf-8-sig").splitlines()))


def test_rf01_cajero_no_ve_reportes(api):
    for ruta in ("inventario", "ventas", "cierres", "clientes-frecuentes"):
        api.error(403, "GET", f"/reportes/{ruta}", "cajero")


def test_rf17_valorizacion_coincide_con_el_csv(api, crear_producto, abastecer):
    abastecer(crear_producto("A", costo_unitario=0.33), 7)
    abastecer(crear_producto("B", costo_unitario=1.27, unidad_medida="KILOGRAMO"), 3.335)
    pantalla = api.ok("GET", "/reportes/inventario")[0]
    filas = leer_csv(api.pedir("GET", "/reportes/inventario?formato=csv"))
    suma = sum(Decimal(fila[-1]) for fila in filas[1:-1])
    assert suma == Decimal(filas[-1][-1]) == Decimal("6.55")
    assert pantalla["valorizacion_total"] == 6.55
    pdf = api.pedir("GET", "/reportes/inventario?formato=pdf")
    assert pdf.mimetype == "application/pdf" and pdf.data.startswith(b"%PDF")


def test_rf17_filtros_por_estado_y_categoria(api, crear_producto, abastecer):
    crear_producto("AGOTADO")
    abastecer(crear_producto("BAJO", stock_minimo=5), 5)
    abastecer(crear_producto("NORMAL", "Otra"), 50)
    abastecer(crear_producto("VENCE", perecible=True), 50, caduca=HOY + timedelta(days=10))

    def codigos(consulta):
        return {i["codigo_barras"] for i in api.ok("GET", f"/reportes/inventario?{consulta}")[0]["items"]}

    assert codigos("estado=AGOTADO") == {"AGOTADO"}
    assert codigos("estado=BAJO_STOCK") == {"BAJO"}
    assert codigos("estado=NORMAL") == {"NORMAL"}
    assert codigos("estado=PROXIMO_A_VENCER") == {"VENCE"}
    assert codigos("estado=PROXIMO_A_VENCER&dias_vencer=5") == set()
    otra = api.ok("GET", "/productos?texto=NORMAL")[0]["id_categoria"]
    assert codigos(f"id_categoria={otra}") == {"NORMAL"}


def test_rf18_total_coincide_con_los_comprobantes(api, caja, crear_producto, abastecer):
    a = crear_producto("A", "Uno", precio_venta=1.15, costo_unitario=0.6)
    b = crear_producto("B", "Dos", precio_venta=2.35, costo_unitario=2, tarifa_iva="CERO")
    abastecer(a, 20)
    abastecer(b, 20)
    emitidas = [vender(api, ("A", 3), ("B", 1)), vender(api, ("A", 1)), vender(api, ("B", 2))]
    anulada = vender(api, ("A", 5))
    api.ok("POST", f"/ventas/{anulada['id_venta']}/anular", json={"motivo": "Prueba de reporte"})

    reporte = api.ok("GET", f"/reportes/ventas?desde={HOY}&hasta={HOY}")[0]
    assert reporte["totales"]["total"] == round(sum(v["total"] for v in emitidas), 2) == 11.65
    assert reporte["totales"]["iva"] == round(sum(v["iva"] for v in emitidas), 2)
    por_codigo = {p["codigo_barras"]: p for p in reporte["productos"]}
    assert (por_codigo["A"]["unidades"], por_codigo["A"]["subtotal"], por_codigo["A"]["utilidad"]) == (4, 4.0, 1.6)
    assert {c["nombre"] for c in reporte["categorias"]} == {"Uno", "Dos"}

    solo_b = api.ok("GET", f"/reportes/ventas?id_producto={b['id_producto']}")[0]
    assert solo_b["totales"]["total"] == 7.05
    admin = api.ok("GET", "/auth/perfil")[0]["id_usuario"]
    assert api.ok("GET", f"/reportes/ventas?id_usuario={admin}")[0]["productos"] == []
    assert api.ok("GET", "/reportes/ventas?hasta=2020-01-01")[0]["totales"]["total"] == 0
    assert leer_csv(api.pedir("GET", "/reportes/ventas?formato=csv"))[-1][6] == "11.65"


def test_rf19_informe_coincide_con_el_cierre(api, caja, crear_producto, abastecer):
    abastecer(crear_producto("A", precio_venta=10), 10)
    vender(api, ("A", 2))
    vender(api, ("A", 1), pagos=[{"metodo": "TARJETA", "monto": 10, "referencia": "L-1"}])
    retiro = {"tipo": "RETIRO", "monto": 15, "justificacion": "Compra de fundas"}
    api.ok("POST", "/cajas/actual/movimientos", "cajero", retiro)
    api.ok("POST", "/cajas/actual/arqueo", "cajero")
    contado = {"efectivo": [{"denominacion": 100, "cantidad": 1}], "total_tarjeta": 10, "total_transferencia": 0}
    cierre = api.ok("POST", "/cajas/actual/cierre", "cajero", contado)[0]

    ruta = f"/reportes/cierres/{cierre['id_cierre']}"
    informe = api.ok("GET", ruta)[0]
    assert informe["cierre"] == cierre and cierre["diferencia"] == -5
    assert informe["cajero"] == "Usuario cajero" and informe["monto_inicial"] == 100
    assert informe["ventas_por_medio"] == {"EFECTIVO": 20, "TARJETA": 10, "TRANSFERENCIA": 0}
    assert [m["monto"] for m in informe["movimientos"]] == [15]
    pdf = api.pedir("GET", ruta + "?formato=pdf")
    assert pdf.mimetype == "application/pdf" and pdf.data.startswith(b"%PDF")
    assert len(api.ok("GET", "/reportes/cierres")) == 1
    api.error(404, "GET", "/reportes/cierres/99")


def test_rf20_clientes_de_mayor_a_menor(api, caja, crear_producto, abastecer):
    abastecer(crear_producto("A", precio_venta=1), 100)
    frecuente = crear_cliente(api)["id_cliente"]
    mayor = crear_cliente(api, tipo_identificacion="PASAPORTE", identificacion="AB12345", nombre="Mayor")
    for cantidad in (1, 2, 2):
        vender(api, ("A", cantidad), id_cliente=frecuente)
    vender(api, ("A", 20), id_cliente=mayor["id_cliente"])
    lista = api.ok("GET", f"/reportes/clientes-frecuentes?desde={HOY}&hasta={HOY}")
    assert [(c["nombre"], c["compras"], c["ticket_promedio"], c["total"]) for c in lista] == [
        ("Mayor", 1, 20, 20), ("Cliente Prueba", 3, 1.67, 5),
    ]
    assert api.pedir("GET", "/reportes/clientes-frecuentes?formato=pdf").data.startswith(b"%PDF")


def test_csv_neutraliza_formulas():
    assert a_csv(["Nombre"], [["=1+1"], [Decimal("-5")]]).decode("utf-8-sig") == "Nombre\r\n'=1+1\r\n-5\r\n"
