"""Acceso a datos del módulo de Clientes."""
from app.comun.repositorio import Filtro, RepositorioBase
from app.database import obtener_conexion
from app.modulos.clientes.modelo import Cliente


class ClienteRepositorio(RepositorioBase[Cliente]):
    modelo, tabla, clave = Cliente, "cliente", "id_cliente"

    def buscar(self, texto, limite, desplazamiento) -> list[Cliente]:
        filtro = Filtro().agregar(
            "(instr(lower(nombre), lower(?)) > 0 OR instr(lower(identificacion), lower(?)) > 0)", texto
        )
        return self._consultar(
            f"SELECT * FROM cliente WHERE {filtro.sql} ORDER BY nombre, id_cliente LIMIT ? OFFSET ?",
            [*filtro.parametros, limite, desplazamiento],
        )

    def compras(self, id_cliente: int) -> list[dict]:
        """Ventas vigentes del cliente, de la más reciente a la más antigua."""
        filas = obtener_conexion().execute(
            """SELECT v.id_venta, v.fecha_hora, v.total, c.numero_secuencial, c.tipo
               FROM venta v JOIN comprobante c ON c.id_venta = v.id_venta
               WHERE v.id_cliente = ? AND v.estado = 'CONFIRMADA' ORDER BY v.id_venta DESC""",
            [id_cliente],
        )
        return [dict(fila) for fila in filas]

    def categorias_frecuentes(self, id_cliente: int, maximo: int = 3) -> list[str]:
        """Categorías presentes en más compras; los empates se ordenan por nombre."""
        filas = obtener_conexion().execute(
            """SELECT c.nombre FROM venta v
               JOIN detalle_venta d ON d.id_venta = v.id_venta
               JOIN producto p ON p.id_producto = d.id_producto
               JOIN categoria c ON c.id_categoria = p.id_categoria
               WHERE v.id_cliente = ? AND v.estado = 'CONFIRMADA'
               GROUP BY c.id_categoria
               ORDER BY COUNT(DISTINCT v.id_venta) DESC, c.nombre LIMIT ?""",
            [id_cliente, maximo],
        )
        return [fila["nombre"] for fila in filas]
