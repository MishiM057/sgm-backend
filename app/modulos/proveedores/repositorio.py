"""Acceso a datos del módulo de Proveedores."""
from app.comun.repositorio import Filtro, RepositorioBase
from app.modulos.proveedores.modelo import DetalleOrdenCompra, OrdenCompra, Proveedor


class ProveedorRepositorio(RepositorioBase[Proveedor]):
    modelo, tabla, clave = Proveedor, "proveedor", "id_proveedor"

    def buscar(self, texto, limite, desplazamiento) -> list[Proveedor]:
        filtro = Filtro().agregar(
            "(instr(lower(razon_social), lower(?)) > 0 OR instr(lower(nombre_comercial), lower(?)) > 0"
            " OR instr(ruc, ?) > 0)",
            texto,
        )
        return self._consultar(
            f"SELECT * FROM proveedor WHERE {filtro.sql} ORDER BY razon_social LIMIT ? OFFSET ?",
            [*filtro.parametros, limite, desplazamiento],
        )


class DetalleOrdenRepositorio(RepositorioBase[DetalleOrdenCompra]):
    modelo, tabla, clave = DetalleOrdenCompra, "detalle_orden_compra", "id_detalle_orden"

    def de_orden(self, id_orden: int) -> list[DetalleOrdenCompra]:
        return self._consultar(
            """SELECT d.*, p.nombre AS producto FROM detalle_orden_compra d
               JOIN producto p ON p.id_producto = d.id_producto
               WHERE d.id_orden = ? ORDER BY d.id_detalle_orden""",
            [id_orden],
        )


class OrdenCompraRepositorio(RepositorioBase[OrdenCompra]):
    modelo, tabla, clave = OrdenCompra, "orden_compra", "id_orden"

    def __init__(self, detalles: DetalleOrdenRepositorio):
        self.detalles = detalles

    def buscar(
        self, id_orden=None, id_proveedor=None, desde=None, hasta=None, estado=None,
        limite=-1, desplazamiento=0,
    ) -> list[OrdenCompra]:
        filtro = (
            Filtro()
            .agregar("o.id_orden = ?", id_orden)
            .agregar("o.id_proveedor = ?", id_proveedor)
            .agregar("date(o.fecha) >= ?", desde)
            .agregar("date(o.fecha) <= ?", hasta)
            .agregar("o.estado = ?", estado)
        )
        ordenes = self._consultar(
            f"""SELECT o.*, p.razon_social AS proveedor FROM orden_compra o
                JOIN proveedor p ON p.id_proveedor = o.id_proveedor
                WHERE {filtro.sql} ORDER BY o.fecha DESC, o.id_orden DESC LIMIT ? OFFSET ?""",
            [*filtro.parametros, limite, desplazamiento],
        )
        for orden in ordenes:
            orden.detalles = self.detalles.de_orden(orden.id_orden)
        return ordenes
