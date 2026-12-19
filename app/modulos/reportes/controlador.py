"""Servicios REST de Reportes. Con 'formato' se elige JSON, CSV o PDF."""
from flask import Blueprint

from app.comun.api import archivo, ruta
from app.comun.seguridad import ADMINISTRADOR, BODEGUERO
from app.modulos.reportes import esquemas as e
from app.modulos.reportes.exportador import a_csv, a_pdf
from app.modulos.reportes.servicio import reporte_servicio

bp = Blueprint("reportes", __name__)
SOLO_ADMIN = (ADMINISTRADOR,)
PDF, CSV = "application/pdf", "text/csv"


def _exportar(formato: str, nombre: str, titulo: str, encabezados: list[str], filas: list[list]):
    if formato == "csv":
        return archivo(a_csv(encabezados, filas), f"{CSV}; charset=utf-8", f"{nombre}.csv")
    return archivo(a_pdf(titulo, [("", encabezados, filas)]), PDF, f"{nombre}.pdf")


@ruta(bp, "GET", "/reportes/inventario", resumen="Inventario valorizado",
      roles=(ADMINISTRADOR, BODEGUERO), consulta=e.InventarioFiltros, salida=e.InventarioSalida,
      archivos=(CSV, PDF))
def reporte_inventario(filtros):
    reporte = reporte_servicio.inventario(filtros)
    if filtros.formato == "json":
        return reporte
    filas = [
        [i.codigo_barras, i.producto, i.categoria, ", ".join(i.estados).replace("_", " "), i.proxima_caducidad or "",
         i.cantidad, i.costo_unitario, i.precio_venta, i.valorizacion]
        for i in reporte.items
    ]
    filas.append(["TOTAL", "", "", "", "", None, None, None, reporte.valorizacion_total])
    encabezados = ["Código", "Producto", "Categoría", "Estado", "Caduca", "Stock", "Costo", "PVP", "Valor"]
    return _exportar(filtros.formato, "inventario", "Reporte de inventario", encabezados, filas)


@ruta(bp, "GET", "/reportes/ventas", resumen="Ventas por producto y categoría", roles=SOLO_ADMIN,
      consulta=e.VentasFiltros, salida=e.VentasSalida, archivos=(CSV, PDF))
def reporte_ventas(filtros):
    reporte = reporte_servicio.ventas(filtros)
    if filtros.formato == "json":
        return reporte
    filas = [
        [r.codigo_barras, r.nombre, r.categoria, r.unidades, r.subtotal, r.iva, r.total, r.utilidad]
        for r in [*reporte.productos, reporte.totales]
    ]
    encabezados = ["Código", "Producto", "Categoría", "Unidades", "Subtotal", "IVA", "Total", "Utilidad"]
    return _exportar(filtros.formato, "ventas", "Reporte de ventas", encabezados, filas)


@ruta(bp, "GET", "/reportes/cierres", resumen="Listar cierres de caja", roles=SOLO_ADMIN,
      consulta=e.CierresFiltros, salida=e.CierreResumenSalida)
def listar_cierres(filtros):
    return reporte_servicio.cierres(filtros)


@ruta(bp, "GET", "/reportes/cierres/<int:id_cierre>", resumen="Informe de un cierre de caja",
      roles=SOLO_ADMIN, consulta=e.InformeFiltros, salida=e.InformeCierreSalida, archivos=(PDF,))
def informe_cierre(id_cierre, filtros):
    informe = reporte_servicio.informe_cierre(id_cierre)
    if filtros.formato == "json":
        return informe
    c = informe.cierre
    secciones = [
        ("Turno", ["Dato", "Valor"], [
            ["Cajero responsable", informe.cajero],
            ["Apertura", informe.fecha_apertura.replace("T", " ")],
            ["Cierre", c.fecha_cierre.replace("T", " ")],
            ["Fondo inicial", f"{informe.monto_inicial:.2f}"],
            ["Resultado", f"{c.resultado} ({c.diferencia:.2f} USD)"],
        ]),
        ("Arqueo por medio de pago", ["Medio", "Ventas", "Esperado", "Contado", "Diferencia"], [
            ["Efectivo", informe.ventas_por_medio["EFECTIVO"], c.efectivo_esperado, c.efectivo_contado,
             c.diferencia_efectivo],
            ["Tarjeta", informe.ventas_por_medio["TARJETA"], c.tarjeta_esperado, c.tarjeta_contado,
             c.diferencia_tarjeta],
            ["Transferencia", informe.ventas_por_medio["TRANSFERENCIA"], c.transferencia_esperado,
             c.transferencia_contado, c.diferencia_transferencia],
        ]),
        ("Movimientos manuales de efectivo", ["Fecha", "Tipo", "Justificación", "Monto"], [
            [m.fecha.replace("T", " "), m.tipo, m.justificacion, m.efecto] for m in informe.movimientos
        ]),
    ]
    contenido = a_pdf(f"Cierre de caja N.º {id_cierre}", secciones, horizontal=False)
    return archivo(contenido, PDF, f"cierre_{id_cierre}.pdf")


@ruta(bp, "GET", "/reportes/clientes-frecuentes", resumen="Clientes frecuentes", roles=SOLO_ADMIN,
      consulta=e.FrecuentesFiltros, salida=e.ClienteFrecuenteSalida, archivos=(CSV, PDF))
def clientes_frecuentes(filtros):
    clientes = reporte_servicio.clientes_frecuentes(filtros)
    if filtros.formato == "json":
        return clientes
    filas = [[c.identificacion, c.nombre, c.compras, c.ticket_promedio, c.total] for c in clientes]
    encabezados = ["Identificación", "Cliente", "Compras", "Ticket promedio", "Total"]
    return _exportar(filtros.formato, "clientes_frecuentes", "Clientes frecuentes", encabezados, filas)
