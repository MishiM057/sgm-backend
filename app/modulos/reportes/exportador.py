"""Convierte los reportes a CSV y PDF."""
import csv
from datetime import datetime
from io import BytesIO, StringIO
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

ESTILOS = getSampleStyleSheet()


def a_csv(encabezados: list[str], filas: list[list]) -> bytes:
    """UTF-8 con BOM, para que Excel muestre bien las tildes."""
    texto = StringIO()
    escritor = csv.writer(texto)
    escritor.writerow(encabezados)
    escritor.writerows([[_celda_segura(v) for v in fila] for fila in filas])
    return texto.getvalue().encode("utf-8-sig")


def _celda_segura(valor):
    """Evita que Excel ejecute como fórmula un texto escrito por un usuario."""
    if isinstance(valor, str) and valor[:1] in ("=", "+", "-", "@", "\t", "\r"):
        return "'" + valor
    return "" if valor is None else valor


def a_pdf(titulo: str, secciones: list[tuple[str, list[str], list[list]]], horizontal=True) -> bytes:
    """Cada sección es (subtítulo, encabezados, filas)."""
    salida = BytesIO()
    documento = SimpleDocTemplate(
        salida, pagesize=landscape(A4) if horizontal else A4, title=titulo,
        leftMargin=15 * mm, rightMargin=15 * mm, topMargin=15 * mm, bottomMargin=15 * mm,
    )
    partes = [
        Paragraph(escape(titulo), ESTILOS["Title"]),
        Paragraph(f"Generado el {datetime.now():%d/%m/%Y %H:%M}", ESTILOS["Normal"]),
        Spacer(1, 5 * mm),
    ]
    for subtitulo, encabezados, filas in secciones:
        if subtitulo:
            partes.append(Paragraph(escape(subtitulo), ESTILOS["Heading3"]))
        partes += [_tabla(encabezados, filas, documento.width), Spacer(1, 5 * mm)]
    documento.build(partes)
    return salida.getvalue()


def _tabla(encabezados: list[str], filas: list[list], ancho: float) -> Table:
    # Las columnas de texto reciben el doble de ancho que las numéricas.
    textos = [all(isinstance(f[i], str) for f in filas) for i in range(len(encabezados))]
    pesos = [2 if texto else 1 for texto in textos]
    anchos = [ancho * p / sum(pesos) for p in pesos]
    datos = [[Paragraph(f"<b>{escape(t)}</b>", ESTILOS["BodyText"]) for t in encabezados]]
    for fila in filas or [["Sin datos"] + [""] * (len(encabezados) - 1)]:
        datos.append(
            [
                Paragraph(escape(v), ESTILOS["BodyText"]) if isinstance(v, str) else _numero(v)
                for v in fila
            ]
        )
    tabla = Table(datos, colWidths=anchos, repeatRows=1)
    tabla.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#DCE6F1")),
                ("GRID", (0, 0), (-1, -1), 0.4, colors.grey),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("ALIGN", (0, 1), (-1, -1), "RIGHT"),
            ]
        )
    )
    return tabla


def _numero(valor) -> str:
    if valor is None:
        return ""
    if isinstance(valor, int):
        return str(valor)
    # Las cantidades por peso o volumen pueden tener un tercer decimal.
    return f"{valor:.2f}" if valor == round(valor, 2) else f"{valor:.3f}"
