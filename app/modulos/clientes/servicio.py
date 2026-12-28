"""Reglas de negocio de Clientes (RF-15, RF-16)."""
from decimal import Decimal

from app.comun.errores import ErrorNegocio, NoEncontrado
from app.database import transaccion
from app.modulos.clientes.modelo import Cliente, FichaCliente
from app.modulos.clientes.repositorio import ClienteRepositorio


class ClienteServicio:
    def __init__(self, repositorio: ClienteRepositorio):
        self.repositorio = repositorio

    def buscar(self, filtros) -> list[Cliente]:
        return self.repositorio.buscar(**filtros.model_dump())

    def obtener(self, id_cliente: int) -> Cliente:
        cliente = self.repositorio.buscar_por_id(id_cliente)
        if cliente is None:
            raise NoEncontrado("El cliente no existe.", "id_cliente")
        return cliente

    def crear(self, datos) -> Cliente:
        with transaccion():
            self._validar_identificacion(datos.identificacion, None)
            return self.repositorio.guardar(Cliente(**datos.model_dump()))

    def editar(self, id_cliente: int, datos) -> Cliente:
        with transaccion():
            self.obtener(id_cliente)
            self._validar_identificacion(datos.identificacion, id_cliente)
            return self.repositorio.guardar(Cliente(**datos.model_dump(), id_cliente=id_cliente))

    def ficha(self, id_cliente: int) -> FichaCliente:
        """Historial, total acumulado, última visita y tres categorías más frecuentes (RF-16)."""
        cliente = self.obtener(id_cliente)
        compras = self.repositorio.compras(id_cliente)
        return FichaCliente(
            cliente=cliente,
            cantidad_compras=len(compras),
            total_acumulado=sum((c["total"] for c in compras), Decimal("0")),
            ultima_visita=compras[0]["fecha_hora"] if compras else None,
            categorias_frecuentes=self.repositorio.categorias_frecuentes(id_cliente),
            compras=compras,
        )

    def _validar_identificacion(self, identificacion: str, id_propio: int | None) -> None:
        if self.repositorio.existe_otro("identificacion", identificacion, id_propio):
            raise ErrorNegocio("Ya existe un cliente con esa identificación.", "identificacion")


cliente_servicio = ClienteServicio(ClienteRepositorio())
