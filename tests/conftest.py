"""Datos y funciones compartidos por todas las pruebas."""
import pytest

from app import create_app
from app.modulos.configuracion.esquemas import UsuarioCrear
from app.modulos.configuracion.servicio import usuario_servicio

CLAVE = "Clave.Prueba1"
USUARIOS = {
    "admin": ("ADMINISTRADOR", "0100000009"),
    "cajero": ("CAJERO", "0100000017"),
    "bodega": ("BODEGUERO", "0100000025"),
}
PARAMETROS = {
    "nombre_comercial": "Mini Prueba",
    "razon_social": "Mini Prueba S.A.",
    "ruc": "0190000001001",
    "direccion": "Calle de prueba 1",
    "porcentaje_iva": 15,
    "monto_max_consumidor_final": 50,
    "secuencial_inicial": 1,
}


class Api:
    """Cliente HTTP que agrega el token del usuario indicado en 'como'."""

    def __init__(self, cliente):
        self.cliente = cliente
        self.tokens = {}

    def token(self, usuario):
        if usuario not in self.tokens:
            r = self.cliente.post(
                "/api/auth/login", json={"nombre_usuario": usuario, "contrasena": CLAVE}
            )
            assert r.status_code == 200, r.json
            self.tokens[usuario] = r.json["data"][0]["token"]
        return self.tokens[usuario]

    def pedir(self, metodo, ruta, como="admin", json=None):
        cabeceras = {"Authorization": f"Bearer {self.token(como)}"} if como else {}
        return self.cliente.open("/api" + ruta, method=metodo, json=json, headers=cabeceras)

    def ok(self, metodo, ruta, como="admin", json=None):
        """Ejecuta la petición, exige que sea correcta y devuelve la lista 'data'."""
        r = self.pedir(metodo, ruta, como, json)
        assert r.status_code in (200, 201), r.json
        return r.json["data"]

    def error(self, estado, metodo, ruta, como="admin", json=None):
        """Ejecuta la petición, exige el código de error y devuelve el primer error."""
        r = self.pedir(metodo, ruta, como, json)
        assert r.status_code == estado, (r.status_code, r.json)
        assert r.json["data"] == []
        return r.json["errors"][0]


@pytest.fixture
def app(tmp_path):
    app = create_app(
        {
            "TESTING": True,
            "BASE_DATOS": str(tmp_path / "prueba.db"),
            "CARPETA_RESPALDOS": str(tmp_path / "respaldos"),
            "CLAVE_JWT": "clave-solo-para-las-pruebas-automatizadas",
        }
    )
    with app.app_context():
        for nombre, (rol, cedula) in USUARIOS.items():
            usuario_servicio.crear(
                UsuarioCrear(
                    nombres=f"Usuario {nombre}", cedula=cedula, nombre_usuario=nombre,
                    rol=rol, contrasena=CLAVE,
                )
            )
    return app


@pytest.fixture
def api(app):
    cliente = Api(app.test_client())
    cliente.ok("PUT", "/parametros", json=PARAMETROS)
    return cliente


@pytest.fixture
def crear_producto(api):
    """Crea productos con valores por defecto; cada prueba cambia solo lo que necesita."""
    categorias = {}

    def crear(codigo="SKU-1", categoria="General", **cambios):
        if categoria not in categorias:
            nueva = api.ok("POST", "/categorias", json={"nombre": categoria})[0]
            categorias[categoria] = nueva["id_categoria"]
        datos = {
            "codigo_barras": codigo,
            "nombre": f"Producto {codigo}",
            "id_categoria": categorias[categoria],
            "unidad_medida": "UNIDAD",
            "costo_unitario": 0.60,
            "precio_venta": 1.15,
            "tarifa_iva": "GENERAL",
            "stock_minimo": 5,
            "perecible": False,
        }
        return api.ok("POST", "/productos", json=datos | cambios)[0]

    return crear


@pytest.fixture
def proveedor(api):
    return api.ok(
        "POST",
        "/proveedores",
        json={
            "ruc": "0190000002001", "razon_social": "Distribuidora Prueba S.A.",
            "nombre_comercial": "Distribuidora Prueba", "telefono": "072000000",
            "correo": "ventas@ejemplo.com", "direccion": "Bodega 1", "plazo_credito_dias": 15,
        },
    )[0]


@pytest.fixture
def abastecer(api, proveedor):
    """Ingresa mercadería con factura para que un producto tenga stock."""

    def ingresar(producto, cantidad, caduca=None, costo=None):
        item = {
            "id_producto": producto["id_producto"],
            "cantidad": cantidad,
            "costo_unitario": producto["costo_unitario"] if costo is None else costo,
            "ubicacion": "Percha 1",
        }
        if caduca:
            item["fecha_caducidad"] = str(caduca)
        numero = f"001-001-{ingresar.numero:09d}"
        ingresar.numero += 1
        return api.ok(
            "POST", "/recepciones", "bodega",
            {"id_proveedor": proveedor["id_proveedor"], "numero_factura": numero, "items": [item]},
        )[0]

    ingresar.numero = 1
    return ingresar
