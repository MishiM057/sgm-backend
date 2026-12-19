"""Pruebas de RF-09, RF-10, RF-11, RF-13, RF-16, RNF-01 y RNF-03."""
import sqlite3
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta

import pytest

from app.modulos.ventas.servicio import venta_servicio
from tests.conftest import CLAVE, PARAMETROS
from tests.test_clientes import crear_cliente
from tests.test_inventario import stock

HOY = date.today()
AUTORIZACION = {"nombre_usuario": "admin", "contrasena": CLAVE}


@pytest.fixture
def caja(api):
    return api.ok("POST", "/cajas/apertura", "cajero", {"monto_inicial": 100})[0]


def pedido(*items, pagos=None, **extra):
    """Cada ítem es (código, cantidad). Por defecto se paga con 50 USD en efectivo."""
    return {
        "items": [{"codigo": codigo, "cantidad": cantidad} for codigo, cantidad in items],
        "pagos": pagos or [{"metodo": "EFECTIVO", "monto": 50}],
    } | extra


def vender(api, *items, **extra):
    return api.ok("POST", "/ventas", "cajero", pedido(*items, **extra))[0]


def cotizar(api, *items, **extra):
    datos = {"items": [{"codigo": c, "cantidad": n} for c, n in items]} | extra
    return api.ok("POST", "/ventas/cotizar", "cajero", datos)[0]


def test_rf12_no_se_vende_sin_abrir_caja(api, crear_producto, abastecer):
    abastecer(crear_producto("A"), 10)
    assert "apertura" in api.error(409, "POST", "/ventas", "cajero", pedido(("A", 1)))["mensaje"]
    api.ok("POST", "/cajas/apertura", "cajero", {"monto_inicial": 10})
    api.ok("POST", "/cajas/actual/arqueo", "cajero")
    assert "arqueo" in api.error(409, "POST", "/ventas", "cajero", pedido(("A", 1)))["mensaje"]


def test_rf09_subtotales_e_iva_suman_el_total(api, caja, crear_producto, abastecer):
    abastecer(crear_producto("A", precio_venta=1.15), 10)
    abastecer(crear_producto("B", precio_venta=0.99), 10)
    abastecer(crear_producto("C", precio_venta=2.35, tarifa_iva="CERO"), 10)
    venta = cotizar(api, ("A", 1), ("B", 3), ("C", 2))
    assert [(d["subtotal"], d["iva"], d["total"]) for d in venta["detalles"]] == [
        (1.0, 0.15, 1.15), (2.58, 0.39, 2.97), (4.7, 0.0, 4.7),
    ]
    assert (venta["subtotal"], venta["iva"], venta["total"]) == (8.28, 0.54, 8.82)


def test_rf09_bloquea_si_supera_el_stock(api, caja, crear_producto, abastecer):
    producto = crear_producto("A")
    abastecer(producto, 3)
    assert "Stock insuficiente" in api.error(409, "POST", "/ventas", "cajero", pedido(("A", 4)))["mensaje"]
    api.error(409, "POST", "/ventas", "cajero", pedido(("A", 2), ("A", 2)))  # Escaneado dos veces
    assert stock(api, producto) == 3


def test_rf03_la_siguiente_venta_usa_el_nuevo_iva(api, caja, crear_producto, abastecer):
    abastecer(crear_producto("A", precio_venta=1.15), 10)
    assert vender(api, ("A", 1))["iva"] == 0.15
    api.ok("PUT", "/parametros", json=PARAMETROS | {"porcentaje_iva": 12})
    nueva = vender(api, ("A", 1))
    assert (nueva["subtotal"], nueva["iva"]) == (1.03, 0.12)


def test_rf06_venta_descuenta_stock_y_genera_alerta(api, caja, crear_producto, abastecer):
    """Ejemplo 5.2 de la SRS: 10 iniciales + 20 recibidas - 3 vendidas = 27."""
    producto = crear_producto("A", stock_minimo=25)
    abastecer(producto, 10)
    abastecer(producto, 20)
    vender(api, ("A", 3))
    assert stock(api, producto) == 27
    assert api.ok("GET", "/inventario/alertas") == []
    vender(api, ("A", 2))
    assert [a["codigo_barras"] for a in api.ok("GET", "/inventario/alertas")] == ["A"]


def test_no_se_venden_lotes_caducados(app, api, caja, crear_producto, abastecer):
    producto = crear_producto("A", perecible=True)
    abastecer(producto, 5, caduca=HOY)
    abastecer(producto, 2, caduca=HOY + timedelta(days=10))
    with sqlite3.connect(app.config["BASE_DATOS"]) as conexion:
        conexion.execute("UPDATE lote SET fecha_caducidad = '2020-01-01' WHERE cantidad = 5")
    api.error(409, "POST", "/ventas", "cajero", pedido(("A", 3)))
    vender(api, ("A", 2))
    assert stock(api, producto) == 5  # Lo caducado sigue registrado hasta darlo de baja


def test_rf10_promociones_automaticas(api, caja, crear_producto, abastecer):
    a = crear_producto("A", precio_venta=2)
    b = crear_producto("B", precio_venta=10, categoria="Oferta")
    abastecer(a, 20)
    abastecer(b, 20)
    vigente = {"fecha_inicio": str(HOY), "fecha_fin": str(HOY)}
    vencida = {"fecha_inicio": str(HOY - timedelta(days=9)), "fecha_fin": str(HOY - timedelta(days=1))}
    crear = lambda **datos: api.ok("POST", "/promociones", json={"nombre": "Promo"} | datos)[0]
    tres_por_dos = crear(tipo="CANTIDAD", lleva=3, paga=2, id_producto=a["id_producto"], **vigente)
    crear(tipo="PORCENTAJE", porcentaje=90, id_producto=a["id_producto"], **vencida)
    crear(tipo="PORCENTAJE", porcentaje=10, id_categoria=b["id_categoria"], **vigente)

    venta = cotizar(api, ("A", 7), ("B", 1))
    assert [d["descuento"] for d in venta["detalles"]] == [4.0, 1.0]
    assert venta["total"] == 19.0
    api.ok("PATCH", f"/promociones/{tres_por_dos['id_promocion']}/estado", json={"estado": "INACTIVO"})
    assert cotizar(api, ("A", 7))["descuento"] == 0
    api.error(422, "POST", "/promociones", json={"nombre": "Mala", "tipo": "CANTIDAD", "lleva": 2, "paga": 2,
                                                 "id_producto": a["id_producto"]} | vigente)


def test_rf10_descuento_manual_requiere_administrador(api, caja, crear_producto, abastecer):
    abastecer(crear_producto("A", precio_venta=5), 10)
    datos = pedido(("A", 1))
    datos["items"][0]["descuento_manual"] = 1
    api.error(403, "POST", "/ventas", "cajero", datos)
    api.error(403, "POST", "/ventas", "cajero", datos | {"autorizacion": AUTORIZACION | {"contrasena": "x"}})
    assert api.ok("POST", "/ventas", "cajero", datos | {"autorizacion": AUTORIZACION})[0]["total"] == 4
    registro = api.ok("GET", "/auditoria?operacion=DESCUENTO_MANUAL")
    assert len(registro) == 1 and "Autoriza: admin" in registro[0]["descripcion"]


def test_rf13_pago_combinado_con_vuelto(api, caja, crear_producto, abastecer):
    """Ejemplo de la SRS: 14.25 con 10.00 de transferencia y 5.00 en efectivo."""
    abastecer(crear_producto("A", precio_venta=14.25), 5)
    pagos = [
        {"metodo": "TRANSFERENCIA", "monto": 10, "referencia": "TR-1"},
        {"metodo": "EFECTIVO", "monto": 5},
    ]
    venta = vender(api, ("A", 1), pagos=pagos)
    assert venta["vuelto"] == 0.75 and len(venta["pagos"]) == 2

    api.ok("POST", "/cajas/actual/arqueo", "cajero")
    contado = {"efectivo": [{"denominacion": 100, "cantidad": 1}], "total_tarjeta": 0, "total_transferencia": 10}
    cierre = api.ok("POST", "/cajas/actual/cierre", "cajero", contado)[0]
    assert (cierre["efectivo_esperado"], cierre["transferencia_esperado"]) == (104.25, 10)
    assert (cierre["diferencia"], cierre["resultado"]) == (-4.25, "FALTANTE")


def test_rf13_pagos_invalidos(api, caja, crear_producto, abastecer):
    producto = crear_producto("A", precio_venta=14.25)
    abastecer(producto, 5)
    tarjeta = {"metodo": "TARJETA", "monto": 20, "referencia": "L-1"}
    for pagos in ([{"metodo": "EFECTIVO", "monto": 14.24}], [tarjeta], [{"metodo": "TARJETA", "monto": 14.25}]):
        api.error(422, "POST", "/ventas", "cajero", pedido(("A", 1), pagos=pagos))
    assert stock(api, producto) == 5


def test_rf11_comprobante_completo_y_secuencial(api, caja, crear_producto, abastecer):
    abastecer(crear_producto("A", precio_venta=1.15), 10)
    cliente = crear_cliente(api)
    primera = vender(api, ("A", 1))
    segunda = vender(api, ("A", 2), id_cliente=cliente["id_cliente"], tipo_comprobante="FACTURA")
    assert segunda["numero_secuencial"] == primera["numero_secuencial"] + 1

    ruta = f"/ventas/{segunda['id_venta']}/comprobante"
    c = api.ok("GET", ruta, "cajero")[0]
    assert c["emisor"]["ruc"] == PARAMETROS["ruc"] and c["tipo"] == "FACTURA"
    assert c["comprador"]["identificacion"] == cliente["identificacion"]
    assert c["items"][0]["cantidad"] == 2 and c["total"] == 2.3 and c["iva"] == 0.3
    assert c["pagos"][0]["metodo"] == "EFECTIVO" and c["numero"] == "000000002"
    pdf = api.pedir("GET", ruta + ".pdf", "cajero")
    assert pdf.status_code == 200 and pdf.data.startswith(b"%PDF")

    api.ok("PUT", "/parametros", json=PARAMETROS | {"razon_social": "Otra S.A."})
    assert api.ok("GET", ruta, "cajero")[0]["emisor"]["razon_social"] == PARAMETROS["razon_social"]


def test_rf11_limite_de_consumidor_final(api, caja, crear_producto, abastecer):
    abastecer(crear_producto("A", precio_venta=50.01), 5)
    pagos = [{"metodo": "EFECTIVO", "monto": 60}]
    assert api.error(409, "POST", "/ventas", "cajero", pedido(("A", 1), pagos=pagos))["campo"] == "id_cliente"
    vender(api, ("A", 1), pagos=pagos, id_cliente=crear_cliente(api)["id_cliente"])
    api.error(422, "POST", "/ventas", "cajero", pedido(("A", 1), pagos=pagos, tipo_comprobante="FACTURA"))


def test_rnf03_si_falla_el_comprobante_no_queda_nada(app, api, caja, crear_producto, abastecer, monkeypatch):
    producto = crear_producto("A")
    abastecer(producto, 5)

    def falla(*_):
        raise RuntimeError("fallo simulado")

    app.config["PROPAGATE_EXCEPTIONS"] = False
    monkeypatch.setattr(venta_servicio, "_emitir", falla)
    api.error(500, "POST", "/ventas", "cajero", pedido(("A", 2)))
    assert stock(api, producto) == 5
    with sqlite3.connect(app.config["BASE_DATOS"]) as conexion:
        for tabla in ("venta", "detalle_venta", "pago", "comprobante", "movimiento_caja"):
            assert conexion.execute(f"SELECT COUNT(*) FROM {tabla}").fetchone()[0] == 0, tabla


def test_rnf03_dos_cajas_no_venden_la_misma_unidad(app, api, caja, crear_producto, abastecer):
    producto = crear_producto("A")
    abastecer(producto, 3)
    api.ok("POST", "/cajas/apertura", "admin", {"monto_inicial": 10})
    tokens = [api.token("cajero"), api.token("admin")] * 4

    def intentar(token):
        cabeceras = {"Authorization": f"Bearer {token}"}
        return app.test_client().post("/api/ventas", json=pedido(("A", 1)), headers=cabeceras).status_code

    with ThreadPoolExecutor(8) as hilos:
        estados = list(hilos.map(intentar, tokens))
    assert sorted(estados) == [201] * 3 + [409] * 5
    assert stock(api, producto) == 0
    numeros = [v["numero_secuencial"] for v in api.ok("GET", "/ventas")]
    assert sorted(numeros) == [1, 2, 3]


def test_rnf02_anular_devuelve_stock_y_dinero(api, caja, crear_producto, abastecer):
    producto = crear_producto("A", perecible=True)
    abastecer(producto, 2, caduca=HOY + timedelta(days=5))
    abastecer(producto, 2, caduca=HOY + timedelta(days=9))
    venta = vender(api, ("A", 3))
    ruta = f"/ventas/{venta['id_venta']}/anular"
    motivo = {"motivo": "Producto equivocado"}
    api.error(403, "POST", ruta, "cajero", motivo)
    assert api.ok("POST", ruta, "admin", motivo)[0]["estado"] == "ANULADA"
    api.error(409, "POST", ruta, "admin", motivo)

    lotes = api.ok("GET", f"/inventario/lotes?id_producto={producto['id_producto']}")
    assert [l["cantidad_disponible"] for l in lotes] == [2, 2] and stock(api, producto) == 4
    assert len(api.ok("GET", "/auditoria?operacion=ANULAR_COMPROBANTE")) == 1
    api.ok("POST", "/cajas/actual/arqueo", "cajero")
    contado = {"efectivo": [{"denominacion": 100, "cantidad": 1}], "total_tarjeta": 0, "total_transferencia": 0}
    assert api.ok("POST", "/cajas/actual/cierre", "cajero", contado)[0]["resultado"] == "CUADRADO"


def test_rf16_ficha_del_cliente(api, caja, crear_producto, abastecer):
    for codigo, categoria in (("L", "Lácteos"), ("B", "Bebidas"), ("P", "Panadería"), ("Z", "Limpieza")):
        abastecer(crear_producto(codigo, categoria, precio_venta=1.5), 50)
    cliente = crear_cliente(api)["id_cliente"]
    vender(api, ("B", 1), ("L", 1), ("P", 1), id_cliente=cliente)
    vender(api, ("B", 1), ("L", 1), ("P", 1), id_cliente=cliente)
    vender(api, ("B", 1), ("L", 1), id_cliente=cliente)
    ultima = vender(api, ("B", 1), ("Z", 9), id_cliente=cliente)
    vender(api, ("Z", 1))  # Consumidor Final: no cuenta

    ficha = api.ok("GET", f"/clientes/{cliente}/ficha", "cajero")[0]
    assert ficha["cantidad_compras"] == 4 and ficha["total_acumulado"] == 27.0
    assert ficha["ultima_visita"] == ultima["fecha_hora"]
    assert ficha["categorias_frecuentes"] == ["Bebidas", "Lácteos", "Panadería"]


def test_un_cajero_solo_ve_sus_ventas(api, caja, crear_producto, abastecer):
    abastecer(crear_producto("A"), 5)
    api.ok("POST", "/cajas/apertura", "admin", {"monto_inicial": 0})
    ajena = api.ok("POST", "/ventas", "admin", pedido(("A", 1)))[0]
    propia = vender(api, ("A", 1))
    assert [v["id_venta"] for v in api.ok("GET", "/ventas", "cajero")] == [propia["id_venta"]]
    api.error(404, "GET", f"/ventas/{ajena['id_venta']}", "cajero")
    api.error(404, "GET", f"/ventas/{ajena['id_venta']}/comprobante", "cajero")


def test_rnf01_agregar_un_producto_en_menos_de_500_ms(app, api, caja, crear_producto, abastecer):
    """Con 3500 productos en el catálogo, el máximo del escenario de la SRS."""
    base = crear_producto("A")
    abastecer(base, 10)
    with sqlite3.connect(app.config["BASE_DATOS"]) as conexion:
        conexion.executemany(
            """INSERT INTO producto (id_categoria, codigo_barras, nombre, unidad_medida, costo_unitario,
               precio_venta, tarifa_iva, stock_actual, stock_minimo, perecible, estado)
               VALUES (?, ?, 'Relleno', 'UNIDAD', 1, 2, 'CERO', 0, 0, 0, 'ACTIVO')""",
            [(base["id_categoria"], f"X-{n}") for n in range(3499)],
        )
    inicio = time.perf_counter()
    cotizar(api, ("A", 1))
    assert time.perf_counter() - inicio < 0.5
