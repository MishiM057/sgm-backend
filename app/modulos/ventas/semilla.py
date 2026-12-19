"""Promoción de demostración: lleva 3 gaseosas y paga 2."""
from datetime import date, timedelta

from app.modulos.configuracion.servicio import producto_servicio
from app.modulos.ventas.esquemas import PromocionEntrada
from app.modulos.ventas.servicio import promocion_servicio


def sembrar():
    promocion_servicio.crear(
        PromocionEntrada(
            nombre="Gaseosa: lleva 3, paga 2", tipo="CANTIDAD", lleva=3, paga=2,
            id_producto=producto_servicio.obtener_por_codigo("7860000000027").id_producto,
            fecha_inicio=date.today(), fecha_fin=date.today() + timedelta(days=60),
        )
    )
