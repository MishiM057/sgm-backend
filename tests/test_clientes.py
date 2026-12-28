"""Pruebas de RF-15. RF-16 se prueba en test_ventas.py."""
import pytest

CLIENTE = {
    "tipo_identificacion": "CEDULA", "identificacion": "0100000041", "nombre": "Cliente Prueba",
    "direccion": "Calle 10", "telefono": "0990000000", "correo": "cliente@ejemplo.com",
}


def crear_cliente(api, **cambios):
    return api.ok("POST", "/clientes", "cajero", CLIENTE | cambios)[0]


def test_rf15_digito_verificador_incorrecto(api):
    error = api.error(422, "POST", "/clientes", "cajero", CLIENTE | {"identificacion": "0100000042"})
    assert "dígito verificador" in error["mensaje"]


@pytest.mark.parametrize(
    "tipo, numero, estado",
    [
        ("CEDULA", "0100000041", 201),
        ("CEDULA", "010000004", 422),
        ("CEDULA", "9900000000", 422),
        ("RUC", "0100000041001", 201),
        ("RUC", "0190000004001", 201),
        ("RUC", "0100000042001", 422),
        ("RUC", "0100000041", 422),
        ("PASAPORTE", "AB123456", 201),
        ("PASAPORTE", "AB 123-456", 422),
    ],
)
def test_rf15_tipos_de_identificacion(api, tipo, numero, estado):
    datos = CLIENTE | {"tipo_identificacion": tipo, "identificacion": numero}
    assert api.pedir("POST", "/clientes", "cajero", datos).status_code == estado


def test_rf15_identificacion_unica_y_actualizacion(api):
    cliente = crear_cliente(api)
    assert api.error(409, "POST", "/clientes", "cajero", CLIENTE)["campo"] == "identificacion"
    ruta = f"/clientes/{cliente['id_cliente']}"
    assert api.ok("PUT", ruta, "cajero", CLIENTE | {"nombre": "Nombre Nuevo"})[0]["nombre"] == "Nombre Nuevo"
    assert len(api.ok("GET", "/clientes?texto=nuevo", "cajero")) == 1
    api.error(422, "PUT", ruta, "cajero", CLIENTE | {"correo": "sin-arroba"})
    api.error(403, "GET", "/clientes", "bodega")
