"""Etiquetas de percha en PDF: nombre, código de barras y PVP con impuestos (RF-08)."""
from io import BytesIO

from reportlab.graphics import renderPDF
from reportlab.graphics.barcode import createBarcodeDrawing
from reportlab.lib.units import mm
from reportlab.pdfgen.canvas import Canvas

from app.comun.utilidades import ean13_valido
from app.modulos.configuracion.modelo import Producto

ANCHO, ALTO = 60 * mm, 35 * mm
MARGEN = 4 * mm


def generar_etiquetas(productos: list[Producto]) -> bytes:
    """Una etiqueta por página, del tamaño del adhesivo (60 x 35 mm)."""
    salida = BytesIO()
    lienzo = Canvas(salida, pagesize=(ANCHO, ALTO))
    lienzo.setTitle("Etiquetas de productos")
    for producto in productos:
        lienzo.setFont("Helvetica-Bold", 8)
        lienzo.drawCentredString(ANCHO / 2, ALTO - 5 * mm, producto.nombre[:30])
        codigo = _codigo_barras(producto.codigo_barras)
        renderPDF.draw(codigo, lienzo, (ANCHO - codigo.width) / 2, 10 * mm)
        lienzo.setFont("Helvetica-Bold", 14)
        lienzo.drawCentredString(ANCHO / 2, 3 * mm, f"$ {producto.precio_venta:.2f}")
        lienzo.showPage()
    lienzo.save()
    return salida.getvalue()


def _codigo_barras(codigo: str):
    """EAN-13 si el código lo es; para los SKU internos se usa Code-128."""
    if ean13_valido(codigo):
        return createBarcodeDrawing("EAN13", value=codigo, barHeight=15 * mm, humanReadable=True)
    dibujo = createBarcodeDrawing("Code128", value=codigo, barHeight=12 * mm, humanReadable=True)
    maximo = ANCHO - 2 * MARGEN
    if dibujo.width > maximo:
        dibujo = createBarcodeDrawing(
            "Code128", value=codigo, barHeight=12 * mm, humanReadable=True, width=maximo
        )
    return dibujo
