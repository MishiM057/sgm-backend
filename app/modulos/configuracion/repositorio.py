"""Acceso a datos del módulo de Configuración."""
from app.comun.repositorio import Filtro, RepositorioBase
from app.modulos.configuracion.modelo import Auditoria, Categoria, Parametro, Producto, Usuario


class UsuarioRepositorio(RepositorioBase[Usuario]):
    modelo, tabla, clave = Usuario, "usuario", "id_usuario"


class AuditoriaRepositorio(RepositorioBase[Auditoria]):
    modelo, tabla, clave = Auditoria, "auditoria", "id_auditoria"

    def buscar(self, desde, hasta, operacion, limite, desplazamiento) -> list[Auditoria]:
        filtro = (
            Filtro()
            .agregar("date(a.fecha_hora) >= ?", desde)
            .agregar("date(a.fecha_hora) <= ?", hasta)
            .agregar("a.operacion = ?", operacion)
        )
        return self._consultar(
            f"""SELECT a.*, u.nombre_usuario FROM auditoria a
                JOIN usuario u ON u.id_usuario = a.id_usuario
                WHERE {filtro.sql} ORDER BY a.id_auditoria DESC LIMIT ? OFFSET ?""",
            [*filtro.parametros, limite, desplazamiento],
        )


class CategoriaRepositorio(RepositorioBase[Categoria]):
    modelo, tabla, clave = Categoria, "categoria", "id_categoria"


class ProductoRepositorio(RepositorioBase[Producto]):
    modelo, tabla, clave = Producto, "producto", "id_producto"

    _SELECT = """SELECT p.*, c.nombre AS categoria FROM producto p
                 JOIN categoria c ON c.id_categoria = p.id_categoria"""

    def buscar_por_id(self, identificador: int) -> Producto | None:
        filas = self._consultar(f"{self._SELECT} WHERE p.id_producto = ?", [identificador])
        return filas[0] if filas else None

    def buscar_por_codigo(self, codigo: str) -> Producto | None:
        filas = self._consultar(f"{self._SELECT} WHERE p.codigo_barras = ?", [codigo])
        return filas[0] if filas else None

    def buscar(
        self, texto=None, id_categoria=None, estado=None, bajo_stock=False, limite=-1, desplazamiento=0
    ) -> list[Producto]:
        filtro = (
            Filtro()
            .agregar("(instr(lower(p.nombre), lower(?)) > 0 OR instr(lower(p.codigo_barras), lower(?)) > 0)", texto)
            .agregar("p.id_categoria = ?", id_categoria)
            .agregar("p.estado = ?", estado)
        )
        if bajo_stock:
            filtro.condiciones.append("p.stock_actual <= p.stock_minimo")
        return self._consultar(
            f"{self._SELECT} WHERE {filtro.sql} ORDER BY p.nombre, p.id_producto LIMIT ? OFFSET ?",
            [*filtro.parametros, limite, desplazamiento],
        )


class ParametroRepositorio(RepositorioBase[Parametro]):
    modelo, tabla, clave = Parametro, "parametro", "id_parametro"

    def obtener(self) -> Parametro | None:
        return self.buscar_por_id(1)

    def reemplazar(self, parametro: Parametro) -> Parametro:
        """Crea la única fila la primera vez y después la actualiza."""
        if self.obtener() is None:
            parametro.id_parametro = None  # SQLite asigna 1 en la tabla vacía
        else:
            parametro.id_parametro = 1
        return self.guardar(parametro)
