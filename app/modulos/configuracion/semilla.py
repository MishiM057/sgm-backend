"""Usuarios, parámetros y catálogo de demostración. Son datos ficticios."""
from app.modulos.configuracion.esquemas import (
    CategoriaEntrada,
    ParametroEntrada,
    ProductoEntrada,
    UsuarioCrear,
)
from app.modulos.configuracion.servicio import (
    categoria_servicio,
    parametro_servicio,
    producto_servicio,
    usuario_servicio,
)

USUARIOS = [
    ("Administrador de prueba", "0100000009", "admin", "ADMINISTRADOR", "Admin.2026"),
    ("Cajero de prueba", "0100000017", "cajero", "CAJERO", "Cajero.2026"),
    ("Bodeguero de prueba", "0100000025", "bodega", "BODEGUERO", "Bodega.2026"),
]

# código, nombre, categoría, unidad, costo, pvp, tarifa, stock mínimo, perecible
PRODUCTOS = [
    ("7860000000010", "Leche entera 1 L", "Lácteos", "UNIDAD", "0.80", "1.10", "CERO", "10", True),
    ("7860000000027", "Gaseosa cola 1.35 L", "Bebidas", "UNIDAD", "0.90", "1.50", "GENERAL", "12", False),
    ("7860000000034", "Detergente 1 kg", "Limpieza", "UNIDAD", "2.10", "3.25", "GENERAL", "5", False),
    ("ARROZ-GRANEL", "Arroz a granel", "Abarrotes", "KILOGRAMO", "0.95", "1.30", "CERO", "15", False),
]


def sembrar():
    admin = None
    for nombres, cedula, usuario, rol, clave in USUARIOS:
        creado = usuario_servicio.crear(
            UsuarioCrear(nombres=nombres, cedula=cedula, nombre_usuario=usuario, rol=rol, contrasena=clave),
            admin,
        )
        admin = admin or creado.id_usuario

    # IVA y límite de Consumidor Final: confirmar con la normativa vigente (SRS 4.4).
    parametro_servicio.guardar(
        ParametroEntrada(
            nombre_comercial="Minimercado Demo",
            razon_social="Minimercado Demo S.A.",
            ruc="0190000001001",
            direccion="Dirección de prueba 123",
            porcentaje_iva="15",
            monto_max_consumidor_final="50",
            secuencial_inicial=1,
        ),
        admin,
    )

    categorias = {}
    for nombre in ("Lácteos", "Bebidas", "Limpieza", "Abarrotes"):
        categorias[nombre] = categoria_servicio.crear(CategoriaEntrada(nombre=nombre)).id_categoria

    for codigo, nombre, categoria, unidad, costo, pvp, tarifa, minimo, perecible in PRODUCTOS:
        producto_servicio.crear(
            ProductoEntrada(
                codigo_barras=codigo, nombre=nombre, id_categoria=categorias[categoria],
                unidad_medida=unidad, costo_unitario=costo, precio_venta=pvp, tarifa_iva=tarifa,
                stock_minimo=minimo, perecible=perecible,
            )
        )
