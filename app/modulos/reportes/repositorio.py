"""Consultas de solo lectura para los reportes."""
from app.comun.repositorio import Filtro
from app.database import obtener_conexion


class ReporteRepositorio:
    def caducidades(self) -> dict[int, str]:
        """Caducidad más cercana entre los lotes con existencias de cada producto."""
        filas = obtener_conexion().execute(
            """SELECT id_producto, MIN(fecha_caducidad) AS fecha FROM lote
               WHERE cantidad_disponible > 0 AND fecha_caducidad IS NOT NULL GROUP BY id_producto"""
        )
        return {fila["id_producto"]: fila["fecha"] for fila in filas}

    def lineas_venta(self, desde, hasta, id_categoria, id_producto, id_usuario) -> list:
        """Detalles de las ventas vigentes. Las anuladas no se consideran."""
        filtro = (
            Filtro()
            .agregar("date(v.fecha_hora) >= ?", desde)
            .agregar("date(v.fecha_hora) <= ?", hasta)
            .agregar("p.id_categoria = ?", id_categoria)
            .agregar("p.id_producto = ?", id_producto)
            .agregar("v.id_usuario = ?", id_usuario)
        )
        return obtener_conexion().execute(
            f"""SELECT p.id_producto, p.codigo_barras, p.nombre AS producto, c.nombre AS categoria,
                       d.cantidad, d.subtotal, d.iva, d.total, d.costo_unitario
                FROM detalle_venta d
                JOIN venta v ON v.id_venta = d.id_venta
                JOIN producto p ON p.id_producto = d.id_producto
                JOIN categoria c ON c.id_categoria = p.id_categoria
                WHERE v.estado = 'CONFIRMADA' AND {filtro.sql}""",
            filtro.parametros,
        ).fetchall()

    def ventas_con_cliente(self, desde, hasta) -> list:
        filtro = (
            Filtro()
            .agregar("date(v.fecha_hora) >= ?", desde)
            .agregar("date(v.fecha_hora) <= ?", hasta)
        )
        return obtener_conexion().execute(
            f"""SELECT c.id_cliente, c.identificacion, c.nombre, v.total
                FROM venta v JOIN cliente c ON c.id_cliente = v.id_cliente
                WHERE v.estado = 'CONFIRMADA' AND {filtro.sql}""",
            filtro.parametros,
        ).fetchall()
