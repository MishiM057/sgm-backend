"""Proveedor de demostración. Datos ficticios."""
from app.modulos.proveedores.esquemas import ProveedorEntrada
from app.modulos.proveedores.servicio import proveedor_servicio


def sembrar():
    proveedor_servicio.crear(
        ProveedorEntrada(
            ruc="0190000002001", razon_social="Distribuidora Demo S.A.",
            nombre_comercial="Distribuidora Demo", telefono="072000000",
            correo="ventas@ejemplo.com", direccion="Bodega de prueba 1", plazo_credito_dias=15,
        )
    )
