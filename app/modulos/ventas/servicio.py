"""Reglas de negocio de Ventas (RF-09, RF-10, RF-11, RF-13).

confirmar() implementa el diagrama de secuencia de la SDD: caja abierta, stock,
promociones, pagos y, en una sola transacción (DA-03, RNF-03), el registro de
venta, detalles, pagos, inventario, caja y comprobante.
"""
import json
from datetime import date
from decimal import Decimal

from app.comun.errores import DatoInvalido, ErrorNegocio, NoEncontrado
from app.comun.seguridad import ADMINISTRADOR
from app.comun.utilidades import ahora, redondear, validar_cantidad
from app.database import transaccion
from app.modulos.caja.servicio import caja_servicio
from app.modulos.clientes.servicio import cliente_servicio
from app.modulos.configuracion.modelo import Producto
from app.modulos.configuracion.servicio import (
    auditoria_servicio,
    categoria_servicio,
    parametro_servicio,
    producto_servicio,
    usuario_servicio,
)
from app.modulos.inventario.servicio import inventario_servicio
from app.modulos.ventas.modelo import Comprobante, DetalleVenta, Pago, Promocion, Venta
from app.modulos.ventas.repositorio import (
    ComprobanteRepositorio,
    DetalleVentaRepositorio,
    PagoRepositorio,
    PromocionRepositorio,
    VentaRepositorio,
)

CERO = Decimal("0")


class PromocionServicio:
    def __init__(self, repositorio: PromocionRepositorio):
        self.repositorio = repositorio

    def listar(self) -> list[Promocion]:
        return self.repositorio.listar()

    def crear(self, datos) -> Promocion:
        with transaccion():
            if datos.id_producto is not None:
                producto_servicio.obtener(datos.id_producto)
            else:
                categoria_servicio.obtener(datos.id_categoria)
            valores = datos.model_dump()
            valores["fecha_inicio"] = datos.fecha_inicio.isoformat()
            valores["fecha_fin"] = datos.fecha_fin.isoformat()
            return self.repositorio.guardar(Promocion(**valores))

    def cambiar_estado(self, id_promocion: int, estado: str) -> Promocion:
        with transaccion():
            promocion = self.repositorio.buscar_por_id(id_promocion)
            if promocion is None:
                raise NoEncontrado("La promoción no existe.")
            promocion.estado = estado
            return self.repositorio.guardar(promocion)

    def mejor_descuento(self, producto: Producto, cantidad: Decimal) -> tuple[Decimal, int | None]:
        """Las promociones no se acumulan: se aplica la más conveniente para el cliente."""
        mejor, id_promocion = CERO, None
        hoy = date.today().isoformat()
        for promocion in self.repositorio.vigentes(producto.id_producto, producto.id_categoria, hoy):
            descuento = promocion.descuento(cantidad, producto.precio_venta)
            if descuento > mejor:
                mejor, id_promocion = descuento, promocion.id_promocion
        return mejor, id_promocion


class VentaServicio:
    def __init__(
        self,
        ventas: VentaRepositorio,
        comprobantes: ComprobanteRepositorio,
        promociones: PromocionServicio,
    ):
        self.ventas = ventas
        self.comprobantes = comprobantes
        self.promociones = promociones

    # --- Venta activa (RF-09, RF-10) ---------------------------------------

    def cotizar(self, datos, usuario) -> Venta:
        """Calcula la venta activa sin guardarla."""
        return self._calcular(datos, usuario)[0]

    def _calcular(self, datos, usuario) -> tuple[Venta, str | None]:
        """Devuelve la venta calculada y quién autorizó los descuentos manuales."""
        caja = caja_servicio.exigir_abierta(usuario.id_usuario)
        porcentaje_iva = parametro_servicio.obtener().porcentaje_iva

        autorizador = None
        if any(item.descuento_manual > 0 for item in datos.items):
            autorizador = usuario_servicio.autorizar_administrador(
                usuario, datos.autorizacion
            ).nombre_usuario

        # Un producto escaneado varias veces se agrupa, para que el control de
        # stock y las promociones por cantidad consideren el total.
        agrupados: dict[int, list] = {}
        for item in datos.items:
            producto = producto_servicio.obtener_por_codigo(item.codigo)
            fila = agrupados.setdefault(producto.id_producto, [producto, CERO, CERO])
            fila[1] += item.cantidad
            fila[2] += item.descuento_manual
        detalles = [self._detalle(*fila, porcentaje_iva) for fila in agrupados.values()]

        venta = Venta(
            id_usuario=usuario.id_usuario,
            id_caja=caja.id_caja,
            fecha_hora=ahora(),
            subtotal=sum(d.subtotal for d in detalles),
            descuento=sum(d.descuento for d in detalles),
            iva=sum(d.iva for d in detalles),
            total=sum(d.total for d in detalles),
            detalles=detalles,
        )
        return venta, autorizador

    def _detalle(
        self, producto: Producto, cantidad: Decimal, manual: Decimal, porcentaje_vigente: Decimal
    ) -> DetalleVenta:
        if producto.estado != "ACTIVO":
            raise ErrorNegocio(f"El producto '{producto.nombre}' está inhabilitado.", "codigo")
        validar_cantidad(cantidad, producto.unidad_medida, producto.nombre)
        disponible = inventario_servicio.disponible_para_venta(producto.id_producto)
        if cantidad > disponible:
            raise ErrorNegocio(
                f"Stock insuficiente de '{producto.nombre}': hay {disponible} disponible(s).", "cantidad"
            )

        promocional, id_promocion = self.promociones.mejor_descuento(producto, cantidad)
        descuento = promocional + manual
        total = redondear(cantidad * producto.precio_venta) - descuento
        if total <= 0:
            raise DatoInvalido(f"El valor de '{producto.nombre}' debe ser mayor que cero.", "items")

        # El PVP ya incluye IVA: se separa la base y el impuesto es la diferencia,
        # así subtotal + IVA coincide siempre con el total, al centavo.
        porcentaje = producto.porcentaje_iva(porcentaje_vigente)
        subtotal = redondear(total * 100 / (100 + porcentaje))
        return DetalleVenta(
            id_producto=producto.id_producto,
            cantidad=cantidad,
            precio_unitario=producto.precio_venta,
            descuento=descuento,
            porcentaje_iva=porcentaje,
            subtotal=subtotal,
            iva=total - subtotal,
            total=total,
            costo_unitario=producto.costo_unitario,
            id_promocion=id_promocion,
            codigo_barras=producto.codigo_barras,
            producto=producto.nombre,
        )

    # --- Confirmación (RF-11, RF-13, RNF-03) ---------------------------------

    def confirmar(self, datos, usuario) -> Venta:
        with transaccion():
            venta, autorizador = self._calcular(datos, usuario)
            cliente = self._validar_cliente(datos, venta.total)
            venta.id_cliente = cliente.id_cliente if cliente else None
            venta.vuelto = self._calcular_vuelto(datos.pagos, venta.total)

            self.ventas.guardar(venta)
            for detalle in venta.detalles:
                detalle.id_venta = venta.id_venta
                self.ventas.detalles.guardar(detalle)
                inventario_servicio.descontar_venta(
                    detalle.id_producto, detalle.cantidad, venta.id_venta, usuario.id_usuario
                )
            for pago in datos.pagos:
                venta.pagos.append(
                    self.ventas.pagos.guardar(Pago(pago.metodo, pago.monto, pago.referencia, venta.id_venta))
                )
            caja = caja_servicio.exigir_abierta(usuario.id_usuario)
            caja_servicio.registrar_venta(caja, venta.id_venta, self._netos(venta))
            self._emitir(venta, cliente, datos.tipo_comprobante, usuario)
            if autorizador:
                auditoria_servicio.registrar(
                    usuario.id_usuario,
                    "DESCUENTO_MANUAL",
                    f"Venta {venta.id_venta}: "
                    f"{sum(i.descuento_manual for i in datos.items)} USD. Autoriza: {autorizador}",
                )
            return venta

    @staticmethod
    def _validar_cliente(datos, total: Decimal):
        if datos.id_cliente is not None:
            return cliente_servicio.obtener(datos.id_cliente)
        if datos.tipo_comprobante == "FACTURA":
            raise DatoInvalido("Una factura requiere los datos del cliente.", "id_cliente")
        maximo = parametro_servicio.obtener().monto_max_consumidor_final
        if total > maximo:
            raise ErrorNegocio(
                f"El total supera {maximo:.2f} USD: registre los datos del cliente.", "id_cliente"
            )
        return None

    @staticmethod
    def _calcular_vuelto(pagos, total: Decimal) -> Decimal:
        electronico = sum((p.monto for p in pagos if p.metodo != "EFECTIVO"), CERO)
        entregado = sum((p.monto for p in pagos), CERO)
        if electronico > total:
            raise DatoInvalido("Los pagos electrónicos no pueden superar el total.", "pagos")
        if entregado < total:
            raise DatoInvalido(f"Pago insuficiente: faltan {total - entregado:.2f} USD.", "pagos")
        return entregado - total

    @staticmethod
    def _netos(venta: Venta) -> dict[str, Decimal]:
        """Lo que realmente ingresa a la caja por cada medio: el vuelto sale del efectivo."""
        netos = {"EFECTIVO": -venta.vuelto, "TARJETA": CERO, "TRANSFERENCIA": CERO}
        for pago in venta.pagos:
            netos[pago.metodo] += pago.monto
        return netos

    def _emitir(self, venta: Venta, cliente, tipo: str, usuario) -> None:
        parametro = parametro_servicio.obtener()
        secuencial = self.comprobantes.siguiente_secuencial(parametro.secuencial_inicial)
        contenido = {
            "tipo": tipo,
            "numero": f"{secuencial:09d}",
            "fecha_hora": venta.fecha_hora,
            "cajero": usuario.nombres,
            "emisor": {
                "nombre_comercial": parametro.nombre_comercial,
                "razon_social": parametro.razon_social,
                "ruc": parametro.ruc,
                "direccion": parametro.direccion,
            },
            "comprador": {
                "identificacion": cliente.identificacion if cliente else "9999999999999",
                "nombre": cliente.nombre if cliente else "CONSUMIDOR FINAL",
                "direccion": cliente.direccion if cliente else "",
            },
            "items": [
                {
                    "codigo": d.codigo_barras,
                    "descripcion": d.producto,
                    "cantidad": d.cantidad,
                    "precio_unitario": d.precio_unitario,
                    "descuento": d.descuento,
                    "porcentaje_iva": d.porcentaje_iva,
                    "total": d.total,
                }
                for d in venta.detalles
            ],
            "subtotal_gravado": sum((d.subtotal for d in venta.detalles if d.porcentaje_iva > 0), CERO),
            "subtotal_cero": sum((d.subtotal for d in venta.detalles if d.porcentaje_iva == 0), CERO),
            "descuento": venta.descuento,
            "iva": venta.iva,
            "total": venta.total,
            "pagos": [
                {"metodo": p.metodo, "monto": p.monto, "referencia": p.referencia} for p in venta.pagos
            ],
            "vuelto": venta.vuelto,
        }
        self.comprobantes.guardar(
            Comprobante(
                id_venta=venta.id_venta,
                numero_secuencial=secuencial,
                fecha_emision=venta.fecha_hora,
                tipo=tipo,
                contenido=json.dumps(contenido, default=str, ensure_ascii=False),
            )
        )
        venta.numero_secuencial, venta.tipo_comprobante = secuencial, tipo

    # --- Consultas y anulación -----------------------------------------------

    def buscar(self, filtros, usuario) -> list[Venta]:
        criterios = filtros.model_dump()
        if usuario.rol != ADMINISTRADOR:
            criterios["id_usuario"] = usuario.id_usuario
        return self.ventas.buscar(**criterios)

    def obtener(self, id_venta: int, usuario) -> Venta:
        propias = None if usuario.rol == ADMINISTRADOR else usuario.id_usuario
        ventas = self.ventas.buscar(id_venta=id_venta, id_usuario=propias)
        if not ventas:
            raise NoEncontrado("La venta no existe.")
        return ventas[0]

    def comprobante(self, id_venta: int, usuario) -> dict:
        """Permite reimprimir sin duplicar la venta si falla la impresora."""
        venta = self.obtener(id_venta, usuario)
        contenido = json.loads(self.comprobantes.buscar_uno(id_venta=id_venta).contenido)
        return contenido | {"estado": venta.estado}

    def anular(self, id_venta: int, motivo: str, usuario) -> Venta:
        """Devuelve el stock y el dinero, y deja constancia en la bitácora (RNF-02)."""
        with transaccion():
            venta = self.obtener(id_venta, usuario)
            if venta.estado == "ANULADA":
                raise ErrorNegocio("La venta ya está anulada.")
            caja_servicio.registrar_anulacion(
                venta.id_caja, id_venta, self._netos(venta), usuario.id_usuario
            )
            inventario_servicio.devolver_venta(id_venta, usuario.id_usuario)
            venta.estado = "ANULADA"
            self.ventas.guardar(venta)
            auditoria_servicio.registrar(
                usuario.id_usuario,
                "ANULAR_COMPROBANTE",
                f"Comprobante {venta.numero_secuencial:09d}, venta {id_venta}. Motivo: {motivo}",
            )
            return venta


promocion_servicio = PromocionServicio(PromocionRepositorio())
venta_servicio = VentaServicio(
    VentaRepositorio(DetalleVentaRepositorio(), PagoRepositorio()),
    ComprobanteRepositorio(),
    promocion_servicio,
)
