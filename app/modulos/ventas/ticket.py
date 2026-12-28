"""Comprobante de venta en PDF para papel térmico de 80 mm (RF-11)."""
from io import BytesIO

from reportlab.lib.units import mm
from reportlab.lib.utils import simpleSplit
from reportlab.pdfgen.canvas import Canvas

ANCHO = 80 * mm
MARGEN = 4 * mm
UTIL = ANCHO - 2 * MARGEN
LINEA = 4 * mm
NORMAL, NEGRITA = "Helvetica", "Helvetica-Bold"


def generar_ticket(comprobante) -> bytes:
    """Recibe un ComprobanteSalida. El alto de la página depende del contenido."""
    lineas = _lineas(comprobante)
    alto = (len(lineas) + 3) * LINEA
    salida = BytesIO()
    lienzo = Canvas(salida, pagesize=(ANCHO, alto))
    lienzo.setTitle(f"{comprobante.tipo} {comprobante.numero}")
    y = alto - 2 * LINEA
    for izquierda, derecha, fuente, tamano in lineas:
        lienzo.setFont(fuente, tamano)
        if izquierda == "---":
            lienzo.line(MARGEN, y + LINEA / 3, ANCHO - MARGEN, y + LINEA / 3)
        elif derecha is None:
            lienzo.drawCentredString(ANCHO / 2, y, izquierda)
        else:
            lienzo.drawString(MARGEN, y, izquierda)
            lienzo.drawRightString(ANCHO - MARGEN, y, derecha)
        y -= LINEA
    lienzo.save()
    return salida.getvalue()


def _lineas(c) -> list[tuple]:
    """Cada línea es (izquierda, derecha, fuente, tamaño); sin derecha va centrada."""
    lineas = []

    def centrado(texto, fuente=NORMAL, tamano=8):
        lineas.extend((t, None, fuente, tamano) for t in simpleSplit(texto, fuente, tamano, UTIL))

    def par(izquierda, derecha="", fuente=NORMAL, tamano=8):
        lineas.append((izquierda, derecha, fuente, tamano))

    def parrafo(texto):
        for parte in simpleSplit(texto, NORMAL, 8, UTIL):
            par(parte)

    centrado(c.emisor.nombre_comercial, NEGRITA, 11)
    centrado(c.emisor.razon_social)
    centrado(f"RUC: {c.emisor.ruc}")
    centrado(c.emisor.direccion)
    par("---")
    centrado(f"{c.tipo} N.º {c.numero}", NEGRITA, 9)
    if c.estado == "ANULADA":
        centrado("*** ANULADO ***", NEGRITA, 11)
    par(f"Fecha: {c.fecha_hora:%d/%m/%Y %H:%M}")
    parrafo(f"Cajero: {c.cajero}")
    parrafo(f"Cliente: {c.comprador.nombre}")
    par(f"Identificación: {c.comprador.identificacion}")
    if c.comprador.direccion:
        parrafo(f"Dirección: {c.comprador.direccion}")
    par("---")
    for item in c.items:
        parrafo(item.descripcion)
        bruto = item.total + item.descuento
        par(f"   {item.cantidad.normalize():f} x {item.precio_unitario:.2f}", f"{bruto:.2f}")
        if item.descuento:
            par("   Descuento", f"-{item.descuento:.2f}")
    par("---")
    par("Subtotal gravado con IVA", f"{c.subtotal_gravado:.2f}")
    par("Subtotal tarifa 0 %", f"{c.subtotal_cero:.2f}")
    par("IVA", f"{c.iva:.2f}")
    if c.descuento:
        par("Descuento aplicado", f"{c.descuento:.2f}")
    par("TOTAL USD", f"{c.total:.2f}", NEGRITA, 11)
    par("---")
    for pago in c.pagos:
        referencia = f" ({pago.referencia})" if pago.referencia else ""
        par((pago.metodo.capitalize() + referencia)[:38], f"{pago.monto:.2f}")
    par("Vuelto", f"{c.vuelto:.2f}")
    par("---")
    centrado("Gracias por su compra")
    return lineas
