"""Pruebas de RF-04 y RF-05."""
PROVEEDOR = {
    "ruc": "0190000003001", "razon_social": "Lácteos Prueba S.A.", "nombre_comercial": "Lácteos Prueba",
    "telefono": "0990000000", "correo": "pedidos@ejemplo.com", "direccion": "Avenida 1",
    "plazo_credito_dias": 30,
}


def crear_orden(api, proveedor, producto, cantidad=20, costo=0.5):
    detalle = {"id_producto": producto["id_producto"], "cantidad": cantidad, "costo_unitario": costo}
    datos = {"id_proveedor": proveedor["id_proveedor"], "detalles": [detalle]}
    return api.ok("POST", "/ordenes-compra", "bodega", datos)[0]


def test_rf04_ruc_corto_o_repetido(api):
    api.ok("POST", "/proveedores", "bodega", PROVEEDOR)
    corto = api.error(422, "POST", "/proveedores", "bodega", PROVEEDOR | {"ruc": "019000000300"})
    assert corto["campo"] == "ruc" and "13 dígitos" in corto["mensaje"]
    assert api.error(409, "POST", "/proveedores", "bodega", PROVEEDOR)["campo"] == "ruc"


def test_rf04_buscar_y_actualizar(api, proveedor):
    nuevo = api.ok("POST", "/proveedores", "bodega", PROVEEDOR)[0]
    assert len(api.ok("GET", "/proveedores?texto=prueba")) == 2
    ruta = f"/proveedores/{nuevo['id_proveedor']}"
    assert api.ok("PUT", ruta, "bodega", PROVEEDOR | {"plazo_credito_dias": 8})[0]["plazo_credito_dias"] == 8
    api.error(409, "PUT", ruta, "bodega", PROVEEDOR | {"ruc": proveedor["ruc"]})
    api.error(403, "GET", "/proveedores", "cajero")


def test_rf05_historial_por_proveedor(api, proveedor, crear_producto):
    producto = crear_producto()
    otro = api.ok("POST", "/proveedores", "bodega", PROVEEDOR)[0]
    primera = crear_orden(api, proveedor, producto, 20, 0.5)
    segunda = crear_orden(api, proveedor, producto, 3, 1.25)
    crear_orden(api, otro, producto)

    historial = api.ok("GET", f"/ordenes-compra?id_proveedor={proveedor['id_proveedor']}")
    assert [(o["id_orden"], o["estado"], o["total"]) for o in historial] == [
        (segunda["id_orden"], "PENDIENTE", 3.75),
        (primera["id_orden"], "PENDIENTE", 10.0),
    ]
    assert len(api.ok("GET", "/ordenes-compra?estado=RECIBIDO_TOTAL")) == 0
    assert len(api.ok("GET", "/ordenes-compra?hasta=2020-01-01")) == 0
    api.error(422, "GET", "/ordenes-compra?desde=2026-02-01&hasta=2026-01-01")


def test_rf05_anular_orden(api, proveedor, crear_producto):
    orden = crear_orden(api, proveedor, crear_producto())
    ruta = f"/ordenes-compra/{orden['id_orden']}/anular"
    assert api.ok("POST", ruta, "bodega")[0]["estado"] == "ANULADO"
    api.error(409, "POST", ruta, "bodega")
