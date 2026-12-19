"""Acceso a datos del módulo de Ventas."""
from app.comun.repositorio import Filtro, RepositorioBase
from app.database import obtener_conexion
from app.modulos.ventas.modelo import Comprobante, DetalleVenta, Pago, Promocion, Venta


class PromocionRepositorio(RepositorioBase[Promocion]):
    modelo, tabla, clave = Promocion, "promocion", "id_promocion"

    def vigentes(self, id_producto: int, id_categoria: int, fecha: str) -> list[Promocion]:
        return self._consultar(
            """SELECT * FROM promocion
               WHERE estado = 'ACTIVO' AND ? BETWEEN fecha_inicio AND fecha_fin
                 AND (id_producto = ? OR id_categoria = ?) ORDER BY id_promocion""",
            [fecha, id_producto, id_categoria],
        )


class DetalleVentaRepositorio(RepositorioBase[DetalleVenta]):
    modelo, tabla, clave = DetalleVenta, "detalle_venta", "id_detalle_venta"

    def de_venta(self, id_venta: int) -> list[DetalleVenta]:
        return self._consultar(
            """SELECT d.*, p.nombre AS producto, p.codigo_barras FROM detalle_venta d
               JOIN producto p ON p.id_producto = d.id_producto
               WHERE d.id_venta = ? ORDER BY d.id_detalle_venta""",
            [id_venta],
        )


class PagoRepositorio(RepositorioBase[Pago]):
    modelo, tabla, clave = Pago, "pago", "id_pago"


class ComprobanteRepositorio(RepositorioBase[Comprobante]):
    modelo, tabla, clave = Comprobante, "comprobante", "id_comprobante"

    def siguiente_secuencial(self, inicial: int) -> int:
        fila = obtener_conexion().execute("SELECT MAX(numero_secuencial) FROM comprobante").fetchone()
        return max(inicial, (fila[0] or 0) + 1)


class VentaRepositorio(RepositorioBase[Venta]):
    modelo, tabla, clave = Venta, "venta", "id_venta"

    def __init__(self, detalles: DetalleVentaRepositorio, pagos: PagoRepositorio):
        self.detalles = detalles
        self.pagos = pagos

    def buscar(
        self, id_venta=None, desde=None, hasta=None, id_usuario=None, id_cliente=None, estado=None,
        limite=-1, desplazamiento=0,
    ) -> list[Venta]:
        filtro = (
            Filtro()
            .agregar("v.id_venta = ?", id_venta)
            .agregar("date(v.fecha_hora) >= ?", desde)
            .agregar("date(v.fecha_hora) <= ?", hasta)
            .agregar("v.id_usuario = ?", id_usuario)
            .agregar("v.id_cliente = ?", id_cliente)
            .agregar("v.estado = ?", estado)
        )
        ventas = self._consultar(
            f"""SELECT v.*, c.numero_secuencial, c.tipo AS tipo_comprobante FROM venta v
                JOIN comprobante c ON c.id_venta = v.id_venta
                WHERE {filtro.sql} ORDER BY v.id_venta DESC LIMIT ? OFFSET ?""",
            [*filtro.parametros, limite, desplazamiento],
        )
        for venta in ventas:
            venta.detalles = self.detalles.de_venta(venta.id_venta)
            venta.pagos = self.pagos.listar(id_venta=venta.id_venta)
        return ventas
