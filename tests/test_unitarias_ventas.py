"""Pruebas unitarias del módulo Ventas: cálculo de la venta, IVA, pagos y anulaciones."""
import doctest
import unittest
from contextlib import nullcontext
from decimal import Decimal as D
from types import SimpleNamespace
from unittest.mock import Mock, call, patch

import pytest
from pydantic import ValidationError

from app.comun.errores import DatoInvalido, ErrorNegocio
from app.modulos.configuracion.modelo import Producto
from app.modulos.ventas import modelo
from app.modulos.ventas.esquemas import PagoEntrada, PromocionEntrada, VentaEntrada
from app.modulos.ventas.modelo import DetalleVenta, Pago, Promocion, Venta
from app.modulos.ventas.servicio import PromocionServicio, VentaServicio

SERVICIO = "app.modulos.ventas.servicio"
ADMIN = SimpleNamespace(id_usuario=1, rol="ADMINISTRADOR", nombres="Admin")
CAJERO = SimpleNamespace(id_usuario=2, rol="CAJERO", nombres="Cajero")


def producto(**cambios):
    datos = dict(
        id_producto=1, id_categoria=1, codigo_barras="A", nombre="Producto A", unidad_medida="UNIDAD",
        costo_unitario=D("0.60"), precio_venta=D("1.15"), tarifa_iva="GENERAL", stock_minimo=D("5"),
        perecible=False,
    )
    return Producto(**datos | cambios)


def pagos(*pares):
    return [PagoEntrada(metodo=m, monto=monto, referencia=None if m == "EFECTIVO" else "REF-1") for m, monto in pares]


# --- Promociones (doctest y pytest) ------------------------------------------

def test_doctest_del_modelo():
    resultado = doctest.testmod(modelo)
    assert resultado.attempted >= 3 and resultado.failed == 0


@pytest.mark.parametrize(
    "cantidad, esperado",
    [(D("2"), D("0.00")), (D("3"), D("2.00")), (D("6"), D("4.00")), (D("8"), D("4.00"))],
)
def test_promocion_lleva_3_paga_2(cantidad, esperado):
    promocion = Promocion("3x2", "CANTIDAD", "2026-01-01", "2026-12-31", lleva=3, paga=2)
    assert promocion.descuento(cantidad, D("2.00")) == esperado


def test_promocion_por_porcentaje_redondea_al_centavo():
    promocion = Promocion("15 %", "PORCENTAJE", "2026-01-01", "2026-12-31", porcentaje=D("15"))
    assert promocion.descuento(D("1"), D("0.99")) == D("0.15")  # 0.1485 se redondea a 0.15


def test_mejor_descuento_elige_la_promocion_mas_conveniente():
    repositorio = Mock()
    repositorio.vigentes.return_value = [
        Promocion("10 %", "PORCENTAJE", "2026-01-01", "2026-12-31", porcentaje=D("10"), id_promocion=1),
        Promocion("3x2", "CANTIDAD", "2026-01-01", "2026-12-31", lleva=3, paga=2, id_promocion=2),
    ]
    descuento, id_promocion = PromocionServicio(repositorio).mejor_descuento(producto(precio_venta=D("2")), D("3"))
    assert (descuento, id_promocion) == (D("2.00"), 2)


def test_sin_promociones_no_hay_descuento():
    repositorio = Mock()
    repositorio.vigentes.return_value = []
    assert PromocionServicio(repositorio).mejor_descuento(producto(), D("5")) == (0, None)


@pytest.mark.parametrize(
    "cambios, mensaje",
    [
        ({"fecha_inicio": "2026-12-31", "fecha_fin": "2026-01-01"}, "fecha inicial"),
        ({"id_categoria": 3}, "producto o una categoría"),
        ({"lleva": 2, "paga": 2}, "'lleva' debe ser mayor"),
        ({"porcentaje": 10}, "solo 'lleva' y 'paga'"),
    ],
)
def test_promocion_con_datos_incoherentes(cambios, mensaje):
    datos = {"nombre": "Promo", "tipo": "CANTIDAD", "lleva": 3, "paga": 2, "id_producto": 1,
             "fecha_inicio": "2026-01-01", "fecha_fin": "2026-01-31"}
    with pytest.raises(ValidationError) as error:
        PromocionEntrada(**datos | cambios)
    assert mensaje in str(error.value)


# --- Pagos y vuelto (pytest) ---------------------------------------------------

def test_pago_electronico_requiere_referencia():
    with pytest.raises(ValidationError) as error:
        PagoEntrada(metodo="TARJETA", monto=5)
    assert "número de lote o comprobante" in str(error.value)
    assert PagoEntrada(metodo="EFECTIVO", monto=5).referencia is None


@pytest.mark.parametrize(
    "lista, vuelto",
    [
        ([("EFECTIVO", "14.25")], D("0.00")),
        ([("TRANSFERENCIA", "10.00"), ("EFECTIVO", "5.00")], D("0.75")),  # Ejemplo del RF-13
        ([("TARJETA", "14.25")], D("0.00")),
    ],
)
def test_calculo_del_vuelto(lista, vuelto):
    assert VentaServicio._calcular_vuelto(pagos(*lista), D("14.25")) == vuelto


@pytest.mark.parametrize(
    "lista, mensaje",
    [([("EFECTIVO", "14.24")], "faltan 0.01"), ([("TARJETA", "20.00")], "no pueden superar")],
)
def test_pagos_invalidos(lista, mensaje):
    with pytest.raises(DatoInvalido) as error:
        VentaServicio._calcular_vuelto(pagos(*lista), D("14.25"))
    assert mensaje in error.value.mensaje


def test_netos_descuentan_el_vuelto_del_efectivo():
    venta = Venta(2, 1, "2026-12-10T10:00:00", D("12.39"), D("0"), D("1.86"), D("14.25"), vuelto=D("0.75"))
    venta.pagos = [Pago("TRANSFERENCIA", D("10.00"), "TR-1"), Pago("EFECTIVO", D("5.00"))]
    assert VentaServicio._netos(venta) == {"EFECTIVO": D("4.25"), "TARJETA": D("0"), "TRANSFERENCIA": D("10.00")}


# --- Cálculo de cada línea e IVA (unittest + mock) ---------------------------

@patch(f"{SERVICIO}.inventario_servicio")
class DetalleVentaTest(unittest.TestCase):
    def setUp(self):
        self.promociones = Mock()
        self.promociones.mejor_descuento.return_value = (D("0"), None)
        self.servicio = VentaServicio(Mock(), Mock(), self.promociones)

    def test_separa_base_e_iva_cuando_el_pvp_incluye_impuesto(self, inventario):
        inventario.disponible_para_venta.return_value = D("10")
        detalle = self.servicio._detalle(producto(), D("1"), D("0"), D("15"))
        self.assertEqual((detalle.subtotal, detalle.iva, detalle.total), (D("1.00"), D("0.15"), D("1.15")))

    def test_subtotal_mas_iva_siempre_igual_al_total(self, inventario):
        inventario.disponible_para_venta.return_value = D("100")
        for precio in ("0.99", "2.35", "13.47"):
            for cantidad in ("1", "3", "7"):
                detalle = self.servicio._detalle(producto(precio_venta=D(precio)), D(cantidad), D("0"), D("15"))
                self.assertEqual(detalle.subtotal + detalle.iva, detalle.total)

    def test_tarifa_cero_no_genera_iva(self, inventario):
        inventario.disponible_para_venta.return_value = D("10")
        detalle = self.servicio._detalle(producto(tarifa_iva="CERO", precio_venta=D("2.35")), D("2"), D("0"), D("15"))
        self.assertEqual((detalle.porcentaje_iva, detalle.iva, detalle.subtotal), (0, 0, D("4.70")))

    def test_aplica_promocion_y_descuento_manual(self, inventario):
        inventario.disponible_para_venta.return_value = D("10")
        self.promociones.mejor_descuento.return_value = (D("2.00"), 7)
        detalle = self.servicio._detalle(producto(precio_venta=D("2.00")), D("3"), D("0.50"), D("15"))
        self.assertEqual((detalle.descuento, detalle.total, detalle.id_promocion), (D("2.50"), D("3.50"), 7))

    def test_bloquea_si_supera_el_stock(self, inventario):
        inventario.disponible_para_venta.return_value = D("2")
        with self.assertRaises(ErrorNegocio) as error:
            self.servicio._detalle(producto(), D("3"), D("0"), D("15"))
        self.assertIn("Stock insuficiente", error.exception.mensaje)

    def test_rechaza_producto_inhabilitado_y_cantidad_fraccionada(self, inventario):
        inventario.disponible_para_venta.return_value = D("10")
        with self.assertRaises(ErrorNegocio):
            self.servicio._detalle(producto(estado="INACTIVO"), D("1"), D("0"), D("15"))
        with self.assertRaises(DatoInvalido):
            self.servicio._detalle(producto(), D("1.5"), D("0"), D("15"))

    def test_descuento_no_puede_dejar_la_linea_en_cero(self, inventario):
        inventario.disponible_para_venta.return_value = D("10")
        with self.assertRaises(DatoInvalido):
            self.servicio._detalle(producto(), D("1"), D("1.15"), D("15"))


# --- Cliente o Consumidor Final (unittest + mock) ----------------------------

@patch(f"{SERVICIO}.parametro_servicio")
@patch(f"{SERVICIO}.cliente_servicio")
class ConsumidorFinalTest(unittest.TestCase):
    def datos(self, **extra):
        return SimpleNamespace(**{"id_cliente": None, "tipo_comprobante": "TICKET"} | extra)

    def test_consumidor_final_dentro_del_limite(self, clientes, parametros):
        parametros.obtener.return_value.monto_max_consumidor_final = D("50")
        self.assertIsNone(VentaServicio._validar_cliente(self.datos(), D("50.00")))
        clientes.obtener.assert_not_called()

    def test_supera_el_limite_sin_cliente(self, clientes, parametros):
        parametros.obtener.return_value.monto_max_consumidor_final = D("50")
        with self.assertRaises(ErrorNegocio) as error:
            VentaServicio._validar_cliente(self.datos(), D("50.01"))
        self.assertEqual(error.exception.campo, "id_cliente")

    def test_factura_exige_cliente(self, clientes, parametros):
        with self.assertRaises(DatoInvalido):
            VentaServicio._validar_cliente(self.datos(tipo_comprobante="FACTURA"), D("1"))

    def test_con_cliente_registrado_lo_busca(self, clientes, parametros):
        clientes.obtener.return_value = "cliente"
        self.assertEqual(VentaServicio._validar_cliente(self.datos(id_cliente=4), D("80")), "cliente")
        clientes.obtener.assert_called_once_with(4)


# --- Confirmación y anulación (unittest + mock) ------------------------------

def venta_confirmada():
    venta = Venta(2, 9, "2026-12-10T10:00:00", D("2.00"), D("0"), D("0.30"), D("2.30"), id_venta=15)
    venta.detalles = [DetalleVenta(1, D("2"), D("1.15"), D("0"), D("15"), D("2.00"), D("0.30"), D("2.30"), D("0.60"))]
    venta.pagos = [Pago("EFECTIVO", D("5.00"))]
    venta.vuelto, venta.numero_secuencial = D("2.70"), 8
    return venta


@patch(f"{SERVICIO}.transaccion", nullcontext)
@patch(f"{SERVICIO}.auditoria_servicio")
@patch(f"{SERVICIO}.inventario_servicio")
@patch(f"{SERVICIO}.caja_servicio")
class ConfirmarYAnularTest(unittest.TestCase):
    def setUp(self):
        self.repositorio = Mock()
        self.servicio = VentaServicio(self.repositorio, Mock(), Mock())

    def test_confirmar_registra_inventario_pagos_caja_y_comprobante(self, caja, inventario, auditoria):
        venta = venta_confirmada()
        venta.id_venta, venta.pagos = None, []
        self.repositorio.guardar.side_effect = lambda v: setattr(v, "id_venta", 15)
        self.repositorio.pagos.guardar.side_effect = lambda pago: pago
        datos = VentaEntrada(items=[{"codigo": "A", "cantidad": 2}], pagos=[{"metodo": "EFECTIVO", "monto": 5}])
        with patch.object(self.servicio, "_calcular", return_value=(venta, None)), \
                patch.object(self.servicio, "_validar_cliente", return_value=None), \
                patch.object(self.servicio, "_emitir") as emitir:
            resultado = self.servicio.confirmar(datos, CAJERO)

        self.assertEqual((resultado.id_venta, resultado.vuelto, resultado.id_cliente), (15, D("2.70"), None))
        inventario.descontar_venta.assert_called_once_with(1, D("2"), 15, CAJERO.id_usuario)
        caja.registrar_venta.assert_called_once_with(
            caja.exigir_abierta.return_value, 15, {"EFECTIVO": D("2.30"), "TARJETA": 0, "TRANSFERENCIA": 0}
        )
        emitir.assert_called_once_with(venta, None, "TICKET", CAJERO)
        auditoria.registrar.assert_not_called()  # Sin descuento manual no hay registro en la bitácora

    def test_confirmar_no_emite_comprobante_si_falla_el_inventario(self, caja, inventario, auditoria):
        inventario.descontar_venta.side_effect = ErrorNegocio("Stock insuficiente")
        datos = VentaEntrada(items=[{"codigo": "A", "cantidad": 2}], pagos=[{"metodo": "EFECTIVO", "monto": 5}])
        with patch.object(self.servicio, "_calcular", return_value=(venta_confirmada(), None)), \
                patch.object(self.servicio, "_validar_cliente", return_value=None), \
                patch.object(self.servicio, "_emitir") as emitir, self.assertRaises(ErrorNegocio):
            self.servicio.confirmar(datos, CAJERO)
        emitir.assert_not_called()
        caja.registrar_venta.assert_not_called()

    def test_anular_devuelve_dinero_y_stock_y_registra_auditoria(self, caja, inventario, auditoria):
        self.repositorio.buscar.return_value = [venta_confirmada()]
        venta = self.servicio.anular(15, "Producto equivocado", ADMIN)

        self.assertEqual(venta.estado, "ANULADA")
        caja.registrar_anulacion.assert_called_once_with(
            9, 15, {"EFECTIVO": D("2.30"), "TARJETA": 0, "TRANSFERENCIA": 0}, ADMIN.id_usuario
        )
        inventario.devolver_venta.assert_called_once_with(15, ADMIN.id_usuario)
        self.repositorio.guardar.assert_called_once_with(venta)
        operacion, descripcion = auditoria.registrar.call_args.args[1:]
        self.assertEqual(operacion, "ANULAR_COMPROBANTE")
        self.assertIn("000000008", descripcion)
        self.assertIn("Producto equivocado", descripcion)

    def test_no_se_anula_dos_veces(self, caja, inventario, auditoria):
        venta = venta_confirmada()
        venta.estado = "ANULADA"
        self.repositorio.buscar.return_value = [venta]
        with self.assertRaises(ErrorNegocio):
            self.servicio.anular(15, "Otra vez", ADMIN)
        caja.registrar_anulacion.assert_not_called()
        inventario.devolver_venta.assert_not_called()

    def test_cajero_solo_busca_entre_sus_ventas(self, caja, inventario, auditoria):
        self.repositorio.buscar.return_value = [venta_confirmada()]
        self.servicio.obtener(15, CAJERO)
        self.servicio.obtener(15, ADMIN)
        self.assertEqual(
            self.repositorio.buscar.call_args_list,
            [call(id_venta=15, id_usuario=CAJERO.id_usuario), call(id_venta=15, id_usuario=None)],
        )


# --- Cálculo de la venta completa, comprobante y consultas -------------------

@patch(f"{SERVICIO}.inventario_servicio")
@patch(f"{SERVICIO}.producto_servicio")
@patch(f"{SERVICIO}.parametro_servicio")
@patch(f"{SERVICIO}.caja_servicio")
@patch(f"{SERVICIO}.usuario_servicio")
class CalcularVentaTest(unittest.TestCase):
    def setUp(self):
        promociones = Mock()
        promociones.mejor_descuento.return_value = (D("0"), None)
        self.servicio = VentaServicio(Mock(), Mock(), promociones)

    def preparar(self, caja, parametros, productos, inventario):
        caja.exigir_abierta.return_value = SimpleNamespace(id_caja=9)
        parametros.obtener.return_value.porcentaje_iva = D("15")
        catalogo = {"A": producto(), "B": producto(id_producto=2, codigo_barras="B", tarifa_iva="CERO")}
        productos.obtener_por_codigo.side_effect = catalogo.__getitem__
        inventario.disponible_para_venta.return_value = D("10")

    def test_agrupa_un_producto_escaneado_varias_veces(self, usuarios, caja, parametros, productos, inventario):
        self.preparar(caja, parametros, productos, inventario)
        datos = VentaEntrada(items=[{"codigo": "A"}, {"codigo": "B"}, {"codigo": "A", "cantidad": 2}],
                             pagos=[{"metodo": "EFECTIVO", "monto": 10}])
        venta = self.servicio.cotizar(datos, CAJERO)
        self.assertEqual([(d.codigo_barras, d.cantidad) for d in venta.detalles], [("A", 3), ("B", 1)])
        self.assertEqual((venta.subtotal, venta.iva, venta.total, venta.id_caja), (D("4.15"), D("0.45"), D("4.60"), 9))
        usuarios.autorizar_administrador.assert_not_called()

    def test_descuento_manual_pide_autorizacion(self, usuarios, caja, parametros, productos, inventario):
        self.preparar(caja, parametros, productos, inventario)
        usuarios.autorizar_administrador.return_value = SimpleNamespace(nombre_usuario="admin")
        datos = VentaEntrada(items=[{"codigo": "A", "cantidad": 2, "descuento_manual": 0.30}],
                             pagos=[{"metodo": "EFECTIVO", "monto": 10}])
        venta, autorizador = self.servicio._calcular(datos, CAJERO)
        self.assertEqual((autorizador, venta.total, venta.descuento), ("admin", D("2.00"), D("0.30")))
        usuarios.autorizar_administrador.assert_called_once_with(CAJERO, None)

    def test_no_calcula_si_la_caja_no_esta_abierta(self, usuarios, caja, parametros, productos, inventario):
        caja.exigir_abierta.side_effect = ErrorNegocio("No hay un turno activo")
        datos = VentaEntrada(items=[{"codigo": "A"}], pagos=[{"metodo": "EFECTIVO", "monto": 10}])
        with self.assertRaises(ErrorNegocio):
            self.servicio.cotizar(datos, CAJERO)
        productos.obtener_por_codigo.assert_not_called()


@patch(f"{SERVICIO}.parametro_servicio")
def test_emitir_comprobante_de_consumidor_final(parametros):
    import json

    parametros.obtener.return_value = SimpleNamespace(
        secuencial_inicial=1, nombre_comercial="Mini", razon_social="Mini S.A.", ruc="0190000001001",
        direccion="Calle 1",
    )
    comprobantes = Mock()
    comprobantes.siguiente_secuencial.return_value = 27
    venta = venta_confirmada()
    venta.detalles.append(DetalleVenta(2, D("1"), D("2.35"), D("0"), D("0"), D("2.35"), D("0"), D("2.35"), D("2")))
    VentaServicio(Mock(), comprobantes, Mock())._emitir(venta, None, "TICKET", CAJERO)

    guardado = comprobantes.guardar.call_args.args[0]
    contenido = json.loads(guardado.contenido)
    assert (guardado.numero_secuencial, venta.numero_secuencial, contenido["numero"]) == (27, 27, "000000027")
    assert contenido["comprador"] == {"identificacion": "9999999999999", "nombre": "CONSUMIDOR FINAL", "direccion": ""}
    assert (contenido["subtotal_gravado"], contenido["subtotal_cero"]) == ("2.00", "2.35")
    assert contenido["emisor"]["ruc"] == "0190000001001"


def test_cajero_solo_consulta_sus_ventas_y_administrador_todas():
    from app.modulos.ventas.esquemas import VentaFiltros

    repositorio = Mock()
    servicio = VentaServicio(repositorio, Mock(), Mock())
    servicio.buscar(VentaFiltros(id_usuario=1), CAJERO)
    servicio.buscar(VentaFiltros(id_usuario=1), ADMIN)
    usuarios = [llamada.kwargs["id_usuario"] for llamada in repositorio.buscar.call_args_list]
    assert usuarios == [CAJERO.id_usuario, 1]


def test_comprobante_muestra_el_estado_actual_de_la_venta():
    repositorio, comprobantes = Mock(), Mock()
    venta = venta_confirmada()
    venta.estado = "ANULADA"
    repositorio.buscar.return_value = [venta]
    comprobantes.buscar_uno.return_value = SimpleNamespace(contenido='{"numero": "000000008"}')
    resultado = VentaServicio(repositorio, comprobantes, Mock()).comprobante(15, ADMIN)
    assert resultado == {"numero": "000000008", "estado": "ANULADA"}


@patch(f"{SERVICIO}.transaccion", nullcontext)
@patch(f"{SERVICIO}.categoria_servicio")
@patch(f"{SERVICIO}.producto_servicio")
class PromocionServicioTest(unittest.TestCase):
    def setUp(self):
        self.repositorio = Mock()
        self.repositorio.guardar.side_effect = lambda promocion: promocion
        self.servicio = PromocionServicio(self.repositorio)

    def test_crear_por_producto_verifica_que_exista(self, productos, categorias):
        datos = PromocionEntrada(nombre="10 %", tipo="PORCENTAJE", porcentaje=10, id_producto=3,
                                 fecha_inicio="2026-12-01", fecha_fin="2026-12-31")
        promocion = self.servicio.crear(datos)
        productos.obtener.assert_called_once_with(3)
        categorias.obtener.assert_not_called()
        self.assertEqual((promocion.fecha_inicio, promocion.fecha_fin), ("2026-12-01", "2026-12-31"))

    def test_crear_por_categoria(self, productos, categorias):
        datos = PromocionEntrada(nombre="3x2", tipo="CANTIDAD", lleva=3, paga=2, id_categoria=4,
                                 fecha_inicio="2026-12-01", fecha_fin="2026-12-31")
        self.servicio.crear(datos)
        categorias.obtener.assert_called_once_with(4)
        productos.obtener.assert_not_called()

    def test_cambiar_estado(self, productos, categorias):
        from app.comun.errores import NoEncontrado

        self.repositorio.buscar_por_id.return_value = None
        with self.assertRaises(NoEncontrado):
            self.servicio.cambiar_estado(1, "INACTIVO")
        self.repositorio.buscar_por_id.return_value = Promocion("P", "PORCENTAJE", "2026-01-01", "2026-12-31")
        self.assertEqual(self.servicio.cambiar_estado(1, "INACTIVO").estado, "INACTIVO")


# --- Ticket de 80 mm ---------------------------------------------------------

def comprobante_salida(**cambios):
    from app.modulos.ventas.esquemas import ComprobanteSalida

    datos = {
        "tipo": "TICKET", "numero": "000000008", "fecha_hora": "2026-12-10T10:00:00", "estado": "CONFIRMADA",
        "cajero": "Cajero", "emisor": {"nombre_comercial": "Mini", "razon_social": "Mini S.A.",
                                       "ruc": "0190000001001", "direccion": "Calle 1"},
        "comprador": {"identificacion": "9999999999999", "nombre": "CONSUMIDOR FINAL", "direccion": ""},
        "items": [{"codigo": "A", "descripcion": "Gaseosa", "cantidad": 3, "precio_unitario": 1.5,
                   "descuento": 1.5, "porcentaje_iva": 15, "total": 3}],
        "subtotal_gravado": 2.61, "subtotal_cero": 0, "descuento": 1.5, "iva": 0.39, "total": 3,
        "pagos": [{"metodo": "EFECTIVO", "monto": 5, "referencia": None}], "vuelto": 2,
    }
    return ComprobanteSalida.model_validate(datos | cambios)


def test_lineas_del_ticket():
    from app.modulos.ventas.ticket import _lineas

    textos = [(izquierda, derecha) for izquierda, derecha, *_ in _lineas(comprobante_salida())]
    assert ("TOTAL USD", "3.00") in textos
    assert ("   3 x 1.50", "4.50") in textos and ("   Descuento", "-1.50") in textos
    assert ("Vuelto", "2.00") in textos
    assert ("*** ANULADO ***", None) not in textos


def test_ticket_anulado_en_pdf():
    from app.modulos.ventas.ticket import _lineas, generar_ticket

    anulado = comprobante_salida(estado="ANULADA")
    assert ("*** ANULADO ***", None) in [(i, d) for i, d, *_ in _lineas(anulado)]
    assert generar_ticket(anulado).startswith(b"%PDF")
