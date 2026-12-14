"""Pruebas de RF-06, RF-07 y RF-08."""
from datetime import date, timedelta

from tests.conftest import CLAVE
from tests.test_proveedores import crear_orden

MANANA = date.today() + timedelta(days=1)


def stock(api, producto):
    return api.ok("GET", f"/productos/{producto['id_producto']}")[0]["stock_actual"]


def recibir(api, orden, producto, cantidad, **extra):
    item = {"id_producto": producto["id_producto"], "cantidad": cantidad, "costo_unitario": 0.7,
            "ubicacion": "Bodega"} | extra
    return {"id_orden": orden["id_orden"], "items": [item]}


def test_rf07_recepcion_aumenta_stock_y_guarda_caducidad(api, proveedor, crear_producto):
    producto = crear_producto(perecible=True)
    orden = crear_orden(api, proveedor, producto, 20)
    sin_fecha = recibir(api, orden, producto, 20)
    assert api.error(422, "POST", "/recepciones", "bodega", sin_fecha)["campo"] == "fecha_caducidad"
    assert stock(api, producto) == 0  # El error no deja cambios a medias

    datos = recibir(api, orden, producto, 20, fecha_caducidad=str(MANANA))
    lote = api.ok("POST", "/recepciones", "bodega", datos)[0]["lotes"][0]
    assert lote["fecha_caducidad"] == str(MANANA)
    assert stock(api, producto) == 20


def test_rf07_recepcion_parcial_total_y_exceso(api, proveedor, crear_producto):
    producto = crear_producto()
    orden = crear_orden(api, proveedor, producto, 20)
    ruta = f"/ordenes-compra/{orden['id_orden']}"

    api.ok("POST", "/recepciones", "bodega", recibir(api, orden, producto, 8))
    assert api.ok("GET", ruta)[0]["estado"] == "RECIBIDO_PARCIAL"
    api.error(409, "POST", "/recepciones", "bodega", recibir(api, orden, producto, 13))
    api.ok("POST", "/recepciones", "bodega", recibir(api, orden, producto, 12))
    assert api.ok("GET", ruta)[0]["estado"] == "RECIBIDO_TOTAL"
    api.error(409, "POST", "/recepciones", "bodega", recibir(api, orden, producto, 1))
    assert stock(api, producto) == 20


def test_rf07_factura_repetida_y_origen_obligatorio(api, proveedor, crear_producto, abastecer):
    producto = crear_producto()
    abastecer(producto, 5)
    abastecer.numero = 1
    item = {"id_producto": producto["id_producto"], "cantidad": 5, "costo_unitario": 1, "ubicacion": "P1"}
    repetida = {"id_proveedor": proveedor["id_proveedor"], "numero_factura": "001-001-000000001", "items": [item]}
    assert api.error(409, "POST", "/recepciones", "bodega", repetida)["campo"] == "numero_factura"
    api.error(422, "POST", "/recepciones", "bodega", {"items": [item]})


def test_rf06_ajuste_exige_autorizacion_y_queda_en_auditoria(api, crear_producto, abastecer):
    producto = crear_producto()
    abastecer(producto, 10)
    ajuste = {"id_producto": producto["id_producto"], "tipo": "MERMA", "cantidad": 3, "motivo": "Envase roto"}

    api.error(403, "POST", "/inventario/ajustes", "bodega", ajuste)
    falsa = {"nombre_usuario": "cajero", "contrasena": CLAVE}
    api.error(403, "POST", "/inventario/ajustes", "bodega", ajuste | {"autorizacion": falsa})
    api.error(422, "POST", "/inventario/ajustes", "admin", ajuste | {"motivo": ""})
    api.error(409, "POST", "/inventario/ajustes", "admin", ajuste | {"cantidad": 11})
    assert stock(api, producto) == 10

    valida = {"nombre_usuario": "admin", "contrasena": CLAVE}
    api.ok("POST", "/inventario/ajustes", "bodega", ajuste | {"autorizacion": valida})
    assert stock(api, producto) == 7
    registro = api.ok("GET", "/auditoria?operacion=AJUSTE_INVENTARIO")[0]
    assert registro["nombre_usuario"] == "bodega" and "Autoriza: admin" in registro["descripcion"]


def test_rf06_alerta_al_llegar_al_minimo(api, crear_producto, abastecer):
    producto = crear_producto(stock_minimo=5)
    abastecer(producto, 6)
    assert api.ok("GET", "/inventario/alertas", "bodega") == []
    ajuste = {"id_producto": producto["id_producto"], "tipo": "DANO", "cantidad": 1, "motivo": "Golpeado"}
    api.ok("POST", "/inventario/ajustes", "admin", ajuste)
    assert api.ok("GET", "/inventario/alertas", "bodega")[0]["id_producto"] == producto["id_producto"]


def test_rf06_sale_primero_lo_que_caduca_antes(api, crear_producto, abastecer):
    producto = crear_producto(perecible=True)
    abastecer(producto, 5, caduca=MANANA + timedelta(days=30))
    abastecer(producto, 5, caduca=MANANA)
    ajuste = {"id_producto": producto["id_producto"], "tipo": "MERMA", "cantidad": 6, "motivo": "Deterioro"}
    api.ok("POST", "/inventario/ajustes", "admin", ajuste)
    lotes = api.ok("GET", f"/inventario/lotes?id_producto={producto['id_producto']}")
    assert [(l["fecha_caducidad"], l["cantidad_disponible"]) for l in lotes] == [
        (str(MANANA + timedelta(days=30)), 4)
    ]
    movimientos = api.ok("GET", f"/inventario/movimientos?id_producto={producto['id_producto']}")
    assert sum(m["cantidad"] for m in movimientos) == stock(api, producto) == 4


def test_cantidades_decimales_solo_por_peso_o_volumen(api, crear_producto, abastecer, proveedor):
    granel = crear_producto("GRANEL", unidad_medida="KILOGRAMO", stock_minimo=0.5)
    abastecer(granel, 2.75)
    assert stock(api, granel) == 2.75
    unidad = crear_producto("UNIDAD")
    item = {"id_producto": unidad["id_producto"], "cantidad": 1.5, "costo_unitario": 1, "ubicacion": "P1"}
    datos = {"id_proveedor": proveedor["id_proveedor"], "numero_factura": "F-9", "items": [item]}
    api.error(422, "POST", "/recepciones", "bodega", datos)


def test_rf08_etiquetas_en_pdf(api, crear_producto):
    items = [
        {"id_producto": crear_producto("7860000000010")["id_producto"], "copias": 2},
        {"id_producto": crear_producto("SKU-INTERNO")["id_producto"]},
    ]
    r = api.pedir("POST", "/inventario/etiquetas", "bodega", {"items": items})
    assert r.status_code == 200 and r.mimetype == "application/pdf"
    assert r.data.startswith(b"%PDF") and r.data.count(b"/Type /Page\n") == 3
