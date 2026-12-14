"""Reglas de negocio de Proveedores (RF-04) y órdenes de compra (RF-05)."""
from decimal import Decimal

from app.comun.errores import DatoInvalido, ErrorNegocio, NoEncontrado
from app.comun.utilidades import ahora, redondear, validar_cantidad
from app.database import transaccion
from app.modulos.configuracion.servicio import auditoria_servicio, producto_servicio
from app.modulos.proveedores.modelo import DetalleOrdenCompra, OrdenCompra, Proveedor
from app.modulos.proveedores.repositorio import (
    DetalleOrdenRepositorio,
    OrdenCompraRepositorio,
    ProveedorRepositorio,
)


class ProveedorServicio:
    def __init__(self, repositorio: ProveedorRepositorio):
        self.repositorio = repositorio

    def buscar(self, filtros) -> list[Proveedor]:
        return self.repositorio.buscar(**filtros.model_dump())

    def obtener(self, id_proveedor: int) -> Proveedor:
        proveedor = self.repositorio.buscar_por_id(id_proveedor)
        if proveedor is None:
            raise NoEncontrado("El proveedor no existe.", "id_proveedor")
        return proveedor

    def crear(self, datos) -> Proveedor:
        with transaccion():
            self._validar_ruc(datos.ruc, None)
            return self.repositorio.guardar(Proveedor(**datos.model_dump()))

    def editar(self, id_proveedor: int, datos) -> Proveedor:
        with transaccion():
            self.obtener(id_proveedor)
            self._validar_ruc(datos.ruc, id_proveedor)
            return self.repositorio.guardar(Proveedor(**datos.model_dump(), id_proveedor=id_proveedor))

    def _validar_ruc(self, ruc: str, id_propio: int | None) -> None:
        if self.repositorio.existe_otro("ruc", ruc, id_propio):
            raise ErrorNegocio("Ya existe un proveedor con ese RUC.", "ruc")


class OrdenCompraServicio:
    def __init__(self, repositorio: OrdenCompraRepositorio, proveedores: ProveedorServicio):
        self.repositorio = repositorio
        self.proveedores = proveedores

    def buscar(self, filtros) -> list[OrdenCompra]:
        return self.repositorio.buscar(**filtros.model_dump())

    def obtener(self, id_orden: int) -> OrdenCompra:
        ordenes = self.repositorio.buscar(id_orden=id_orden)
        if not ordenes:
            raise NoEncontrado("La orden de compra no existe.", "id_orden")
        return ordenes[0]

    def crear(self, datos, id_usuario: int) -> OrdenCompra:
        with transaccion():
            self.proveedores.obtener(datos.id_proveedor)
            if len({d.id_producto for d in datos.detalles}) != len(datos.detalles):
                raise DatoInvalido("Hay productos repetidos en la orden.", "detalles")
            for d in datos.detalles:
                producto = producto_servicio.obtener_activo(d.id_producto)
                validar_cantidad(d.cantidad, producto.unidad_medida, producto.nombre)

            total = sum((redondear(d.cantidad * d.costo_unitario) for d in datos.detalles), Decimal("0"))
            orden = self.repositorio.guardar(OrdenCompra(datos.id_proveedor, id_usuario, ahora(), total))
            for d in datos.detalles:
                self.repositorio.detalles.guardar(
                    DetalleOrdenCompra(d.id_producto, d.cantidad, d.costo_unitario, id_orden=orden.id_orden)
                )
            return self.obtener(orden.id_orden)

    def anular(self, id_orden: int, id_usuario: int) -> OrdenCompra:
        with transaccion():
            orden = self.obtener(id_orden)
            if orden.estado != "PENDIENTE":
                raise ErrorNegocio("Solo se puede anular una orden pendiente.", "estado")
            orden.estado = "ANULADO"
            self.repositorio.guardar(orden)
            auditoria_servicio.registrar(id_usuario, "ANULAR_ORDEN_COMPRA", f"Orden {id_orden}")
            return orden

    def registrar_recibido(self, id_orden: int, cantidades: dict[int, Decimal]) -> OrdenCompra:
        """Suma lo recibido y actualiza el estado. Lo usa el módulo de Inventario (RF-07)."""
        with transaccion():
            orden = self.obtener(id_orden)
            if orden.estado not in ("PENDIENTE", "RECIBIDO_PARCIAL"):
                raise ErrorNegocio(f"La orden está en estado {orden.estado}.", "id_orden")
            detalles = {d.id_producto: d for d in orden.detalles}
            for id_producto, cantidad in cantidades.items():
                detalle = detalles.get(id_producto)
                if detalle is None:
                    raise ErrorNegocio(f"El producto {id_producto} no está en la orden.", "id_producto")
                if cantidad > detalle.cantidad_pendiente:
                    raise ErrorNegocio(
                        f"'{detalle.producto}': se reciben {cantidad} y solo faltan "
                        f"{detalle.cantidad_pendiente}.",
                        "cantidad",
                    )
                detalle.cantidad_recibida += cantidad
                self.repositorio.detalles.guardar(detalle)
            completa = all(d.cantidad_pendiente == 0 for d in orden.detalles)
            orden.estado = "RECIBIDO_TOTAL" if completa else "RECIBIDO_PARCIAL"
            return self.repositorio.guardar(orden)


proveedor_servicio = ProveedorServicio(ProveedorRepositorio())
orden_servicio = OrdenCompraServicio(
    OrdenCompraRepositorio(DetalleOrdenRepositorio()), proveedor_servicio
)
