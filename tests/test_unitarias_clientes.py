"""Pruebas unitarias del módulo Clientes: validación de datos y reglas del servicio."""
import unittest
from contextlib import nullcontext
from decimal import Decimal
from unittest.mock import Mock, patch

import pytest
from pydantic import ValidationError

from app.comun.errores import ErrorNegocio, NoEncontrado
from app.modulos.clientes.esquemas import ClienteEntrada
from app.modulos.clientes.modelo import Cliente
from app.modulos.clientes.servicio import ClienteServicio

DATOS = {
    "tipo_identificacion": "CEDULA",
    "identificacion": "0100000041",
    "nombre": "Cliente Prueba",
    "direccion": "Calle 10",
    "telefono": "0990000000",
    "correo": "cliente@ejemplo.com",
}


# --- Validación de los datos de entrada (pytest) ---------------------------

@pytest.mark.parametrize(
    "tipo, numero",
    [("CEDULA", "0100000041"), ("RUC", "0100000041001"), ("RUC", "0190000004001"), ("PASAPORTE", "AB123456")],
)
def test_identificaciones_validas(tipo, numero):
    cliente = ClienteEntrada(**DATOS | {"tipo_identificacion": tipo, "identificacion": numero})
    assert cliente.identificacion == numero


@pytest.mark.parametrize(
    "tipo, numero, mensaje",
    [
        ("CEDULA", "0100000042", "dígito verificador"),
        ("CEDULA", "010000004A", "dígito verificador"),
        ("CEDULA", "9900000000", "dígito verificador"),
        ("RUC", "0100000041", "13 dígitos"),
        ("RUC", "0100000041000", "13 dígitos"),
        ("PASAPORTE", "AB 12-34", "letras y números"),
    ],
)
def test_identificaciones_invalidas(tipo, numero, mensaje):
    with pytest.raises(ValidationError) as error:
        ClienteEntrada(**DATOS | {"tipo_identificacion": tipo, "identificacion": numero})
    assert mensaje in str(error.value)


@pytest.mark.parametrize("campo, valor", [("correo", "sin-arroba"), ("telefono", "09-12"), ("nombre", "A")])
def test_campos_con_formato_incorrecto(campo, valor):
    with pytest.raises(ValidationError) as error:
        ClienteEntrada(**DATOS | {campo: valor})
    assert error.value.errors()[0]["loc"] == (campo,)


def test_recorta_espacios_y_rechaza_campos_extra():
    assert ClienteEntrada(**DATOS | {"nombre": "  Ana Pérez  "}).nombre == "Ana Pérez"
    with pytest.raises(ValidationError):
        ClienteEntrada(**DATOS | {"saldo": 10})


# --- Reglas del servicio con el repositorio simulado (unittest + mock) -----

@patch("app.modulos.clientes.servicio.transaccion", nullcontext)
class ClienteServicioTest(unittest.TestCase):
    def setUp(self):
        self.repositorio = Mock()
        self.repositorio.existe_otro.return_value = False
        self.repositorio.guardar.side_effect = lambda cliente: cliente
        self.servicio = ClienteServicio(self.repositorio)

    def test_crear_guarda_el_cliente_con_sus_datos(self):
        cliente = self.servicio.crear(ClienteEntrada(**DATOS))
        self.repositorio.existe_otro.assert_called_once_with("identificacion", "0100000041", None)
        self.repositorio.guardar.assert_called_once()
        self.assertEqual(cliente.nombre, "Cliente Prueba")
        self.assertEqual(cliente.tipo_identificacion, "CEDULA")

    def test_crear_rechaza_identificacion_repetida_sin_guardar(self):
        self.repositorio.existe_otro.return_value = True
        with self.assertRaises(ErrorNegocio) as error:
            self.servicio.crear(ClienteEntrada(**DATOS))
        self.assertEqual(error.exception.campo, "identificacion")
        self.repositorio.guardar.assert_not_called()

    def test_obtener_cliente_inexistente(self):
        self.repositorio.buscar_por_id.return_value = None
        with self.assertRaises(NoEncontrado):
            self.servicio.obtener(99)

    def test_editar_conserva_el_id_y_excluye_al_mismo_cliente(self):
        self.repositorio.buscar_por_id.return_value = Cliente(**DATOS, id_cliente=5)
        editado = self.servicio.editar(5, ClienteEntrada(**DATOS | {"nombre": "Nombre Nuevo"}))
        self.repositorio.existe_otro.assert_called_once_with("identificacion", "0100000041", 5)
        self.assertEqual((editado.id_cliente, editado.nombre), (5, "Nombre Nuevo"))

    def test_ficha_calcula_total_ultima_visita_y_categorias(self):
        self.repositorio.buscar_por_id.return_value = Cliente(**DATOS, id_cliente=1)
        self.repositorio.compras.return_value = [
            {"id_venta": 3, "fecha_hora": "2026-12-10T10:00:00", "total": Decimal("4.50")},
            {"id_venta": 1, "fecha_hora": "2026-12-01T09:00:00", "total": Decimal("10.25")},
        ]
        self.repositorio.categorias_frecuentes.return_value = ["Bebidas", "Lácteos", "Panadería"]
        ficha = self.servicio.ficha(1)
        self.assertEqual(ficha.cantidad_compras, 2)
        self.assertEqual(ficha.total_acumulado, Decimal("14.75"))
        self.assertEqual(ficha.ultima_visita, "2026-12-10T10:00:00")
        self.assertEqual(ficha.categorias_frecuentes, ["Bebidas", "Lácteos", "Panadería"])

    def test_ficha_de_cliente_sin_compras(self):
        self.repositorio.buscar_por_id.return_value = Cliente(**DATOS, id_cliente=1)
        self.repositorio.compras.return_value = []
        self.repositorio.categorias_frecuentes.return_value = []
        ficha = self.servicio.ficha(1)
        self.assertEqual((ficha.cantidad_compras, ficha.total_acumulado, ficha.ultima_visita), (0, 0, None))

    def test_buscar_envia_los_filtros_al_repositorio(self):
        from app.modulos.clientes.esquemas import ClienteFiltros

        self.repositorio.buscar.return_value = []
        self.servicio.buscar(ClienteFiltros(texto="ana", limite=10))
        self.repositorio.buscar.assert_called_once_with(texto="ana", limite=10, desplazamiento=0)
