"""Acceso a datos del módulo de Inventario."""
from app.comun.repositorio import Filtro, RepositorioBase
from app.modulos.inventario.modelo import Lote, MovimientoInventario, Recepcion


class RecepcionRepositorio(RepositorioBase[Recepcion]):
    modelo, tabla, clave = Recepcion, "recepcion", "id_recepcion"


class LoteRepositorio(RepositorioBase[Lote]):
    modelo, tabla, clave = Lote, "lote", "id_lote"

    def buscar(self, id_producto=None, id_recepcion=None, solo_disponibles=False, caduca_hasta=None) -> list[Lote]:
        """Primero los que caducan antes; los que no caducan van al final."""
        filtro = (
            Filtro()
            .agregar("l.id_producto = ?", id_producto)
            .agregar("l.id_recepcion = ?", id_recepcion)
            .agregar("l.fecha_caducidad <= ?", caduca_hasta)
        )
        if solo_disponibles:
            filtro.condiciones.append("l.cantidad_disponible > 0")
        return self._consultar(
            f"""SELECT l.*, p.nombre AS producto FROM lote l
                JOIN producto p ON p.id_producto = l.id_producto
                WHERE {filtro.sql}
                ORDER BY l.fecha_caducidad IS NULL, l.fecha_caducidad, l.id_lote""",
            filtro.parametros,
        )


class MovimientoInventarioRepositorio(RepositorioBase[MovimientoInventario]):
    modelo, tabla, clave = MovimientoInventario, "movimiento_inventario", "id_movimiento"

    def buscar(self, id_producto, tipo, desde, hasta, limite, desplazamiento) -> list[MovimientoInventario]:
        filtro = (
            Filtro()
            .agregar("m.id_producto = ?", id_producto)
            .agregar("m.tipo = ?", tipo)
            .agregar("date(m.fecha) >= ?", desde)
            .agregar("date(m.fecha) <= ?", hasta)
        )
        return self._consultar(
            f"""SELECT m.*, p.nombre AS producto FROM movimiento_inventario m
                JOIN producto p ON p.id_producto = m.id_producto
                WHERE {filtro.sql} ORDER BY m.id_movimiento DESC LIMIT ? OFFSET ?""",
            [*filtro.parametros, limite, desplazamiento],
        )
