"""Cliente de demostración. Datos ficticios."""
from app.modulos.clientes.esquemas import ClienteEntrada
from app.modulos.clientes.servicio import cliente_servicio


def sembrar():
    cliente_servicio.crear(
        ClienteEntrada(
            tipo_identificacion="CEDULA", identificacion="0100000041", nombre="Cliente de Prueba",
            direccion="Calle de prueba 10", telefono="0990000000", correo="cliente@ejemplo.com",
        )
    )
