"""Repositorio genérico: cumple el papel de CrudRepository en la Figura 1."""
from dataclasses import fields
from typing import Any, Generic, TypeVar

from app.database import obtener_conexion

T = TypeVar("T")

# Marca los atributos de una entidad que no son columnas de su tabla.
NO_COLUMNA = {"columna": False}


class RepositorioBase(Generic[T]):
    """Las subclases definen la entidad, la tabla y la clave primaria.

    Los nombres de tablas y columnas salen siempre del código; los valores
    viajan como parámetros (?), lo que evita la inyección SQL.
    """

    modelo: type[T]
    tabla: str
    clave: str

    def _columnas(self) -> list[str]:
        return [f.name for f in fields(self.modelo) if f.metadata.get("columna", True)]

    def _entidad(self, fila) -> T:
        disponibles = fila.keys()
        return self.modelo(
            **{f.name: fila[f.name] for f in fields(self.modelo) if f.name in disponibles}
        )

    def _consultar(self, sql: str, parametros: tuple | list = ()) -> list[T]:
        return [self._entidad(f) for f in obtener_conexion().execute(sql, parametros)]

    def buscar_por_id(self, identificador: int) -> T | None:
        return self.buscar_uno(**{self.clave: identificador})

    def buscar_uno(self, **criterios: Any) -> T | None:
        encontrados = self.listar(**criterios)
        return encontrados[0] if encontrados else None

    def listar(self, **criterios: Any) -> list[T]:
        donde = " AND ".join(f"{columna} = ?" for columna in criterios) or "1 = 1"
        return self._consultar(
            f"SELECT * FROM {self.tabla} WHERE {donde} ORDER BY {self.clave}",
            list(criterios.values()),
        )

    def existe_otro(self, columna: str, valor: Any, id_propio: int | None = None) -> bool:
        """Indica si otro registro ya usa un valor que debe ser único."""
        sql = f"SELECT 1 FROM {self.tabla} WHERE {columna} = ? AND {self.clave} IS NOT ?"
        return obtener_conexion().execute(sql, [valor, id_propio]).fetchone() is not None

    def guardar(self, entidad: T) -> T:
        """Inserta si la entidad no tiene clave; en caso contrario actualiza."""
        columnas = [c for c in self._columnas() if c != self.clave]
        valores = [getattr(entidad, c) for c in columnas]
        identificador = getattr(entidad, self.clave)
        conexion = obtener_conexion()
        if identificador is None:
            marcas = ", ".join("?" for _ in columnas)
            cursor = conexion.execute(
                f"INSERT INTO {self.tabla} ({', '.join(columnas)}) VALUES ({marcas})", valores
            )
            setattr(entidad, self.clave, cursor.lastrowid)
        else:
            asignaciones = ", ".join(f"{c} = ?" for c in columnas)
            conexion.execute(
                f"UPDATE {self.tabla} SET {asignaciones} WHERE {self.clave} = ?",
                [*valores, identificador],
            )
        return entidad


class Filtro:
    """Arma un WHERE con los filtros opcionales que sí fueron enviados."""

    def __init__(self):
        self.condiciones: list[str] = []
        self.parametros: list[Any] = []

    def agregar(self, condicion: str, valor: Any) -> "Filtro":
        if valor is not None:
            self.condiciones.append(condicion)
            self.parametros.extend([valor] * condicion.count("?"))
        return self

    @property
    def sql(self) -> str:
        return " AND ".join(self.condiciones) or "1 = 1"
