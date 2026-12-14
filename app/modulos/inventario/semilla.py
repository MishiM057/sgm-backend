"""Ingreso de mercadería de demostración, para que los productos tengan stock."""
from datetime import date, timedelta

from app.modulos.configuracion.servicio import producto_servicio, usuario_servicio
from app.modulos.inventario.esquemas import ItemRecepcion, RecepcionEntrada
from app.modulos.inventario.servicio import inventario_servicio
from app.modulos.proveedores.repositorio import ProveedorRepositorio


def sembrar():
    bodeguero = usuario_servicio.repositorio.buscar_uno(nombre_usuario="bodega")
    proveedor = ProveedorRepositorio().listar()[0]
    caducidad = date.today() + timedelta(days=20)
    items = [
        ItemRecepcion(
            id_producto=p.id_producto, cantidad=40, costo_unitario=p.costo_unitario,
            ubicacion="Percha 1", fecha_caducidad=caducidad if p.perecible else None,
        )
        for p in producto_servicio.repositorio.buscar()
    ]
    inventario_servicio.recibir(
        RecepcionEntrada(
            id_proveedor=proveedor.id_proveedor, numero_factura="001-001-000000001", items=items
        ),
        bodeguero.id_usuario,
    )
