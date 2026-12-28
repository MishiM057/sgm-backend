"""Pruebas unitarias de casos de error y límite para Proveedores e Inventario (T02.04)."""
from datetime import date, timedelta
from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import pytest

from app.comun.errores import DatoInvalido, ErrorNegocio, NoEncontrado
from app.modulos.inventario.etiquetas import _codigo_barras
from app.modulos.inventario.servicio import InventarioServicio
from app.modulos.proveedores.servicio import OrdenCompraServicio, ProveedorServicio


# --- Proveedores: casos de error y límite ---

def test_obtener_proveedor_inexistente():
    repo = MagicMock()
    repo.buscar_por_id.return_value = None
    servicio = ProveedorServicio(repo)

    with pytest.raises(NoEncontrado, match="El proveedor no existe"):
        servicio.obtener(999)


def test_obtener_orden_inexistente():
    repo = MagicMock()
    repo.buscar.return_value = []
    servicio = OrdenCompraServicio(repo, MagicMock())

    with pytest.raises(NoEncontrado, match="La orden de compra no existe"):
        servicio.obtener(999)


def test_crear_orden_con_productos_repetidos():
    repo = MagicMock()
    proveedores = MagicMock()
    servicio = OrdenCompraServicio(repo, proveedores)

    datos = SimpleNamespace(
        id_proveedor=1,
        detalles=[
            SimpleNamespace(id_producto=10, cantidad=Decimal("2"), costo_unitario=Decimal("1.50")),
            SimpleNamespace(id_producto=10, cantidad=Decimal("3"), costo_unitario=Decimal("1.50")),
        ],
    )

    with patch("app.modulos.proveedores.servicio.transaccion"):
        with pytest.raises(DatoInvalido, match="productos repetidos"):
            servicio.crear(datos, id_usuario=1)


def test_registrar_recibido_producto_no_esta_en_orden():
    detalle = SimpleNamespace(id_producto=1, producto="Arroz", cantidad_pendiente=Decimal("5"))
    orden = SimpleNamespace(id_orden=1, estado="PENDIENTE", detalles=[detalle])

    repo = MagicMock()
    repo.buscar.return_value = [orden]
    servicio = OrdenCompraServicio(repo, MagicMock())

    with patch("app.modulos.proveedores.servicio.transaccion"):
        with pytest.raises(ErrorNegocio, match="no está en la orden"):
            servicio.registrar_recibido(1, {99: Decimal("1")})


# --- Inventario: caducidad, proveedor distinto y etiqueta larga ---

def test_validar_caducidad_fecha_pasada():
    producto = SimpleNamespace(nombre="Leche", perecible=True)
    ayer = date.today() - timedelta(days=1)

    with pytest.raises(DatoInvalido, match="ya está caducado"):
        InventarioServicio._validar_caducidad(producto, ayer)


def test_recibir_con_proveedor_distinto_a_orden():
    servicio = InventarioServicio(MagicMock(), MagicMock(), MagicMock())
    datos = SimpleNamespace(
        id_orden=1,
        id_proveedor=2,
        numero_factura="001-001-000123",
        items=[
            SimpleNamespace(
                id_producto=5,
                cantidad=Decimal("4"),
                costo_unitario=Decimal("2.00"),
                fecha_caducidad=date.today() + timedelta(days=30),
                ubicacion="B1",
            )
        ],
    )
    producto = SimpleNamespace(nombre="Aceite", unidad_medida="UNIDAD", perecible=False)
    orden_mock = SimpleNamespace(id_proveedor=1)

    with (
        patch("app.modulos.inventario.servicio.transaccion"),
        patch("app.modulos.inventario.servicio.producto_servicio.obtener_activo", return_value=producto),
        patch("app.modulos.inventario.servicio.validar_cantidad"),
        patch("app.modulos.inventario.servicio.orden_servicio.registrar_recibido", return_value=orden_mock),
    ):
        with pytest.raises(ErrorNegocio, match="no corresponde a la orden"):
            servicio.recibir(datos, id_usuario=1)


def test_codigo_barras_sku_largo_se_ajusta_al_ancho():
    dibujo = _codigo_barras("SKU-INTERNO-SUPER-LARGO-DE-PRUEBA-0000123456789")
    assert dibujo.width <= 60 * 2.835  # 60 mm en puntos PDF


# --- Controlador de proveedores: GET /proveedores/<id> ---

def test_controlador_obtener_proveedor(api, proveedor):
    id_proveedor = proveedor["id_proveedor"]
    resultado = api.ok("GET", f"/proveedores/{id_proveedor}")

    assert len(resultado) == 1
    assert resultado[0]["id_proveedor"] == id_proveedor
    assert resultado[0]["ruc"] == proveedor["ruc"]