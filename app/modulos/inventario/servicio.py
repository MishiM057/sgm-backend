"""Reglas de negocio de Inventario (RF-06, RF-07, RF-08).

Regla central: el stock de un producto es siempre la suma de lo disponible en
sus lotes. Por eso el stock solo se modifica desde este servicio.
"""
from datetime import date
from decimal import Decimal

from app.comun.errores import DatoInvalido, ErrorNegocio
from app.comun.utilidades import ahora, validar_cantidad
from app.database import transaccion
from app.modulos.configuracion.modelo import Producto
from app.modulos.configuracion.servicio import auditoria_servicio, producto_servicio, usuario_servicio
from app.modulos.inventario.etiquetas import generar_etiquetas
from app.modulos.inventario.modelo import Lote, MovimientoInventario, Recepcion
from app.modulos.inventario.repositorio import (
    LoteRepositorio,
    MovimientoInventarioRepositorio,
    RecepcionRepositorio,
)
from app.modulos.proveedores.servicio import orden_servicio, proveedor_servicio


class InventarioServicio:
    def __init__(
        self,
        recepciones: RecepcionRepositorio,
        lotes: LoteRepositorio,
        movimientos: MovimientoInventarioRepositorio,
    ):
        self.recepciones = recepciones
        self.lotes = lotes
        self.movimientos = movimientos

    # --- Consultas -------------------------------------------------------

    def alertas(self) -> list[Producto]:
        """Productos activos con stock menor o igual al mínimo (RF-06)."""
        return producto_servicio.repositorio.buscar(estado="ACTIVO", bajo_stock=True)

    def buscar_lotes(self, filtros) -> list[Lote]:
        return self.lotes.buscar(solo_disponibles=True, **filtros.model_dump())

    def buscar_movimientos(self, filtros) -> list[MovimientoInventario]:
        return self.movimientos.buscar(**filtros.model_dump())

    def disponible_para_venta(self, id_producto: int) -> Decimal:
        """Los lotes caducados siguen en el inventario, pero no se pueden vender."""
        lotes = self.lotes.buscar(id_producto=id_producto, solo_disponibles=True)
        return sum((l.cantidad_disponible for l in lotes if not l.caducado), Decimal("0"))

    # --- Recepción de mercadería (RF-07) -----------------------------------

    def recibir(self, datos, id_usuario: int) -> Recepcion:
        with transaccion():
            cantidades: dict[int, Decimal] = {}
            for item in datos.items:
                producto = producto_servicio.obtener_activo(item.id_producto)
                validar_cantidad(item.cantidad, producto.unidad_medida, producto.nombre)
                self._validar_caducidad(producto, item.fecha_caducidad)
                cantidades[item.id_producto] = cantidades.get(item.id_producto, Decimal("0")) + item.cantidad

            if datos.id_orden is not None:
                orden = orden_servicio.registrar_recibido(datos.id_orden, cantidades)
                if datos.id_proveedor not in (None, orden.id_proveedor):
                    raise ErrorNegocio("El proveedor no corresponde a la orden.", "id_proveedor")
                id_proveedor = orden.id_proveedor
            else:
                id_proveedor = proveedor_servicio.obtener(datos.id_proveedor).id_proveedor
                if self.recepciones.buscar_uno(
                    id_proveedor=id_proveedor, numero_factura=datos.numero_factura
                ):
                    raise ErrorNegocio("Esa factura del proveedor ya fue ingresada.", "numero_factura")

            recepcion = self.recepciones.guardar(
                Recepcion(
                    id_proveedor=id_proveedor,
                    id_usuario=id_usuario,
                    fecha=ahora(),
                    cantidad_recibida=sum(cantidades.values()),
                    id_orden=datos.id_orden,
                    numero_factura=datos.numero_factura,
                )
            )
            for item in datos.items:
                self._ingresar_lote(recepcion, item, id_usuario)
            recepcion.lotes = self.lotes.buscar(id_recepcion=recepcion.id_recepcion)
            return recepcion

    @staticmethod
    def _validar_caducidad(producto: Producto, fecha: date | None) -> None:
        if producto.perecible and fecha is None:
            raise DatoInvalido(f"'{producto.nombre}' es perecible: indique la caducidad.", "fecha_caducidad")
        if fecha is not None and fecha < date.today():
            raise DatoInvalido(f"'{producto.nombre}' ya está caducado.", "fecha_caducidad")

    def _ingresar_lote(self, recepcion: Recepcion, item, id_usuario: int) -> None:
        lote = self.lotes.guardar(
            Lote(
                id_producto=item.id_producto,
                id_recepcion=recepcion.id_recepcion,
                fecha_recepcion=date.today().isoformat(),
                cantidad=item.cantidad,
                cantidad_disponible=item.cantidad,
                costo_unitario=item.costo_unitario,
                ubicacion=item.ubicacion,
                fecha_caducidad=item.fecha_caducidad and item.fecha_caducidad.isoformat(),
            )
        )
        producto = producto_servicio.obtener(item.id_producto)
        producto.stock_actual += item.cantidad
        producto.costo_unitario = item.costo_unitario  # Se conserva el último costo real
        producto_servicio.repositorio.guardar(producto)
        motivo = f"Recepción {recepcion.id_recepcion}"
        self._registrar(lote, "RECEPCION", item.cantidad, motivo, id_usuario)

    # --- Salidas y devoluciones (RF-06) ------------------------------------

    def ajustar(self, datos, usuario) -> Producto:
        """Ajuste por merma o daño: exige motivo y autorización de Administrador."""
        with transaccion():
            autorizador = usuario_servicio.autorizar_administrador(usuario, datos.autorizacion)
            producto = producto_servicio.obtener(datos.id_producto)
            validar_cantidad(datos.cantidad, producto.unidad_medida, producto.nombre)
            # Una merma suele ser mercadería vencida: salen primero los lotes caducados.
            self._retirar(producto, datos.cantidad, datos.tipo, datos.motivo, usuario.id_usuario)
            auditoria_servicio.registrar(
                usuario.id_usuario,
                "AJUSTE_INVENTARIO",
                f"{datos.tipo} de {datos.cantidad} en {producto.codigo_barras}. Motivo: {datos.motivo}. "
                f"Autoriza: {autorizador.nombre_usuario}",
            )
            return producto

    def descontar_venta(self, id_producto: int, cantidad: Decimal, id_venta: int, id_usuario: int) -> None:
        """Descuenta una venta confirmada. Lo usa el módulo de Ventas."""
        with transaccion():
            producto = producto_servicio.obtener(id_producto)
            self._retirar(producto, cantidad, "VENTA", f"Venta {id_venta}", id_usuario, id_venta)

    def devolver_venta(self, id_venta: int, id_usuario: int) -> None:
        """Al anular una venta, cada cantidad regresa al lote del que salió."""
        with transaccion():
            for salida in self.movimientos.listar(id_venta=id_venta, tipo="VENTA"):
                lote = self.lotes.buscar_por_id(salida.id_lote)
                lote.cantidad_disponible -= salida.cantidad  # La salida es negativa
                self.lotes.guardar(lote)
                producto = producto_servicio.obtener(salida.id_producto)
                producto.stock_actual -= salida.cantidad
                producto_servicio.repositorio.guardar(producto)
                motivo = f"Anulación de la venta {id_venta}"
                self._registrar(lote, "ANULACION_VENTA", -salida.cantidad, motivo, id_usuario, id_venta)

    def _retirar(
        self, producto: Producto, cantidad: Decimal, tipo: str, motivo: str, id_usuario: int,
        id_venta: int | None = None,
    ) -> None:
        """Saca primero lo que caduca antes. En las ventas omite los lotes caducados."""
        lotes = self.lotes.buscar(id_producto=producto.id_producto, solo_disponibles=True)
        if tipo == "VENTA":
            lotes = [l for l in lotes if not l.caducado]
        disponible = sum((l.cantidad_disponible for l in lotes), Decimal("0"))
        if cantidad > disponible:
            raise ErrorNegocio(
                f"Stock insuficiente de '{producto.nombre}': hay {disponible} disponible(s).", "cantidad"
            )
        pendiente = cantidad
        for lote in lotes:
            if pendiente == 0:
                break
            parte = min(pendiente, lote.cantidad_disponible)
            lote.cantidad_disponible -= parte
            pendiente -= parte
            self.lotes.guardar(lote)
            self._registrar(lote, tipo, -parte, motivo, id_usuario, id_venta)
        producto.stock_actual -= cantidad
        producto_servicio.repositorio.guardar(producto)

    def _registrar(
        self, lote: Lote, tipo: str, cantidad: Decimal, motivo: str, id_usuario: int,
        id_venta: int | None = None,
    ) -> None:
        self.movimientos.guardar(
            MovimientoInventario(
                lote.id_producto, id_usuario, lote.id_lote, tipo, cantidad, ahora(), motivo, id_venta
            )
        )

    # --- Etiquetas (RF-08) -------------------------------------------------

    def etiquetas(self, datos) -> bytes:
        productos = [
            producto
            for item in datos.items
            for producto in [producto_servicio.obtener_activo(item.id_producto)] * item.copias
        ]
        return generar_etiquetas(productos)


inventario_servicio = InventarioServicio(
    RecepcionRepositorio(), LoteRepositorio(), MovimientoInventarioRepositorio()
)
