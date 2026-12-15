"""Acceso a datos del módulo de Caja."""
from app.comun.repositorio import Filtro, RepositorioBase
from app.modulos.caja.modelo import Caja, CierreCaja, MovimientoCaja


class CajaRepositorio(RepositorioBase[Caja]):
    modelo, tabla, clave = Caja, "caja", "id_caja"

    def activa_de(self, id_usuario: int) -> Caja | None:
        filas = self._consultar(
            "SELECT * FROM caja WHERE id_usuario = ? AND estado <> 'CERRADA'", [id_usuario]
        )
        return filas[0] if filas else None


class MovimientoCajaRepositorio(RepositorioBase[MovimientoCaja]):
    modelo, tabla, clave = MovimientoCaja, "movimiento_caja", "id_movimiento"


class CierreCajaRepositorio(RepositorioBase[CierreCaja]):
    modelo, tabla, clave = CierreCaja, "cierre_caja", "id_cierre"

    def buscar(self, id_cierre=None, desde=None, hasta=None, id_usuario=None) -> list[CierreCaja]:
        filtro = (
            Filtro()
            .agregar("c.id_cierre = ?", id_cierre)
            .agregar("date(c.fecha_cierre) >= ?", desde)
            .agregar("date(c.fecha_cierre) <= ?", hasta)
            .agregar("c.id_usuario = ?", id_usuario)
        )
        return self._consultar(
            f"""SELECT c.*, u.nombres AS cajero FROM cierre_caja c
                JOIN usuario u ON u.id_usuario = c.id_usuario
                WHERE {filtro.sql} ORDER BY c.id_cierre DESC""",
            filtro.parametros,
        )
