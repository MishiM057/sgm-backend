"""Cálculo de los reportes (RF-17, RF-18, RF-19, RF-20)."""
from datetime import date, timedelta
from decimal import Decimal

from app.comun.errores import NoEncontrado
from app.comun.utilidades import redondear
from app.modulos.caja.modelo import CierreCaja
from app.modulos.caja.servicio import MEDIOS, caja_servicio
from app.modulos.configuracion.servicio import producto_servicio, usuario_servicio
from app.modulos.reportes.modelo import (
    ClienteFrecuente,
    InformeCierre,
    ItemInventario,
    ReporteInventario,
    ReporteVentas,
    ResumenVentas,
)
from app.modulos.reportes.repositorio import ReporteRepositorio

CERO = Decimal("0")


class ReporteServicio:
    def __init__(self, repositorio: ReporteRepositorio):
        self.repositorio = repositorio

    def inventario(self, filtros) -> ReporteInventario:
        """Incluye productos activos y los inhabilitados que aún tienen existencias."""
        limite = (date.today() + timedelta(days=filtros.dias_vencer)).isoformat()
        caducidades = self.repositorio.caducidades()
        items = []
        for p in producto_servicio.repositorio.buscar(id_categoria=filtros.id_categoria):
            if p.estado == "INACTIVO" and p.stock_actual == 0:
                continue
            caducidad = caducidades.get(p.id_producto)
            estados = []
            if p.stock_actual == 0:
                estados.append("AGOTADO")
            elif p.bajo_stock:
                estados.append("BAJO_STOCK")
            if caducidad and caducidad <= limite:
                estados.append("PROXIMO_A_VENCER")
            estados = estados or ["NORMAL"]
            if filtros.estado and filtros.estado not in estados:
                continue
            items.append(
                ItemInventario(
                    codigo_barras=p.codigo_barras,
                    producto=p.nombre,
                    categoria=p.categoria,
                    estados=estados,
                    cantidad=p.stock_actual,
                    costo_unitario=p.costo_unitario,
                    precio_venta=p.precio_venta,
                    valorizacion=redondear(p.stock_actual * p.costo_unitario),
                    proxima_caducidad=caducidad,
                )
            )
        return ReporteInventario(items, sum((i.valorizacion for i in items), CERO))

    def ventas(self, filtros) -> ReporteVentas:
        productos: dict[int, ResumenVentas] = {}
        categorias: dict[str, ResumenVentas] = {}
        totales = ResumenVentas("TOTAL")
        lineas = self.repositorio.lineas_venta(
            filtros.desde, filtros.hasta, filtros.id_categoria, filtros.id_producto, filtros.id_usuario
        )
        for fila in lineas:
            linea = dict(fila)
            costo = redondear(linea["cantidad"] * linea["costo_unitario"])
            linea["utilidad"] = linea["subtotal"] - costo
            categoria = linea["categoria"]
            productos.setdefault(
                linea["id_producto"],
                ResumenVentas(linea["producto"], categoria, linea["codigo_barras"]),
            ).sumar(linea)
            categorias.setdefault(categoria, ResumenVentas(categoria, categoria)).sumar(linea)
            totales.sumar(linea)

        def por_total(resumenes):
            return sorted(resumenes, key=lambda r: (-r.total, r.nombre))

        return ReporteVentas(por_total(productos.values()), por_total(categorias.values()), totales)

    def cierres(self, filtros) -> list[CierreCaja]:
        return caja_servicio.cierres.buscar(**filtros.model_dump())

    def informe_cierre(self, id_cierre: int) -> InformeCierre:
        encontrados = caja_servicio.cierres.buscar(id_cierre=id_cierre)
        if not encontrados:
            raise NoEncontrado("El cierre de caja no existe.")
        cierre = encontrados[0]
        caja = caja_servicio.cajas.buscar_por_id(cierre.id_caja)
        movimientos = caja_servicio.movimientos.listar(id_caja=caja.id_caja)
        ventas = dict.fromkeys(MEDIOS, CERO)
        for m in movimientos:
            if m.tipo in ("VENTA", "ANULACION"):
                ventas[m.medio] += m.efecto
        return InformeCierre(
            cierre=cierre,
            cajero=usuario_servicio.obtener(caja.id_usuario).nombres,
            fecha_apertura=caja.fecha_apertura,
            monto_inicial=caja.monto_inicial,
            ventas_por_medio=ventas,
            movimientos=[m for m in movimientos if m.tipo in ("INGRESO", "RETIRO")],
        )

    def clientes_frecuentes(self, filtros) -> list[ClienteFrecuente]:
        """De mayor a menor monto; si empatan, primero quien compró más veces."""
        acumulado: dict[int, list] = {}
        for venta in self.repositorio.ventas_con_cliente(filtros.desde, filtros.hasta):
            fila = acumulado.setdefault(
                venta["id_cliente"], [venta["identificacion"], venta["nombre"], 0, CERO]
            )
            fila[2] += 1
            fila[3] += venta["total"]
        clientes = [
            ClienteFrecuente(identificacion, nombre, compras, redondear(total / compras), total)
            for identificacion, nombre, compras, total in acumulado.values()
        ]
        clientes.sort(key=lambda c: (-c.total, -c.compras, c.nombre))
        return clientes[: filtros.limite]


reporte_servicio = ReporteServicio(ReporteRepositorio())
