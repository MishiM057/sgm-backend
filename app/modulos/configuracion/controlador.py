"""Servicios REST de Configuración: sesión, usuarios, catálogo, parámetros y auditoría."""
from flask import Blueprint

from app.comun.api import ruta
from app.comun.esquemas import CambioEstado, Mensaje
from app.comun.seguridad import ADMINISTRADOR, usuario_actual
from app.modulos.configuracion import esquemas as e
from app.modulos.configuracion.servicio import (
    auditoria_servicio,
    categoria_servicio,
    parametro_servicio,
    producto_servicio,
    usuario_servicio,
)

bp = Blueprint("configuracion", __name__)
SOLO_ADMIN = (ADMINISTRADOR,)


@ruta(bp, "POST", "/auth/login", resumen="Iniciar sesión", publico=True,
      entrada=e.Credenciales, salida=e.SesionSalida)
def iniciar_sesion(datos):
    return usuario_servicio.iniciar_sesion(datos)


@ruta(bp, "POST", "/auth/logout", resumen="Cerrar sesión", salida=Mensaje)
def cerrar_sesion():
    usuario_servicio.cerrar_sesion(usuario_actual().id_usuario)
    return {"mensaje": "Sesión cerrada."}


@ruta(bp, "GET", "/auth/perfil", resumen="Datos del usuario conectado", salida=e.UsuarioSalida)
def ver_perfil():
    return usuario_actual()


@ruta(bp, "GET", "/usuarios", resumen="Listar usuarios", roles=SOLO_ADMIN, salida=e.UsuarioSalida)
def listar_usuarios():
    return usuario_servicio.listar()


@ruta(bp, "POST", "/usuarios", resumen="Crear usuario con rol", roles=SOLO_ADMIN,
      entrada=e.UsuarioCrear, salida=e.UsuarioSalida, estado=201)
def crear_usuario(datos):
    return usuario_servicio.crear(datos, usuario_actual().id_usuario)


@ruta(bp, "PUT", "/usuarios/<int:id_usuario>", resumen="Editar usuario", roles=SOLO_ADMIN,
      entrada=e.UsuarioEditar, salida=e.UsuarioSalida)
def editar_usuario(id_usuario, datos):
    return usuario_servicio.editar(id_usuario, datos, usuario_actual().id_usuario)


@ruta(bp, "PATCH", "/usuarios/<int:id_usuario>/estado", resumen="Activar o desactivar usuario",
      roles=SOLO_ADMIN, entrada=CambioEstado, salida=e.UsuarioSalida)
def cambiar_estado_usuario(id_usuario, datos):
    return usuario_servicio.cambiar_estado(id_usuario, datos.estado, usuario_actual().id_usuario)


@ruta(bp, "GET", "/categorias", resumen="Listar categorías", salida=e.CategoriaSalida)
def listar_categorias():
    return categoria_servicio.listar()


@ruta(bp, "POST", "/categorias", resumen="Crear categoría", roles=SOLO_ADMIN,
      entrada=e.CategoriaEntrada, salida=e.CategoriaSalida, estado=201)
def crear_categoria(datos):
    return categoria_servicio.crear(datos)


@ruta(bp, "PUT", "/categorias/<int:id_categoria>", resumen="Editar categoría", roles=SOLO_ADMIN,
      entrada=e.CategoriaEntrada, salida=e.CategoriaSalida)
def editar_categoria(id_categoria, datos):
    return categoria_servicio.editar(id_categoria, datos)


@ruta(bp, "GET", "/productos", resumen="Buscar productos por nombre, código o categoría",
      consulta=e.ProductoFiltros, salida=e.ProductoSalida)
def buscar_productos(filtros):
    return producto_servicio.buscar(filtros)


@ruta(bp, "GET", "/productos/<int:id_producto>", resumen="Consultar un producto",
      salida=e.ProductoSalida)
def obtener_producto(id_producto):
    return producto_servicio.obtener(id_producto)


@ruta(bp, "GET", "/productos/codigo/<codigo>", resumen="Leer código de barras o SKU",
      salida=e.ProductoSalida)
def obtener_producto_por_codigo(codigo):
    return producto_servicio.obtener_por_codigo(codigo)


@ruta(bp, "POST", "/productos", resumen="Registrar producto", roles=SOLO_ADMIN,
      descripcion="El stock inicia en cero y aumenta con las recepciones de mercadería.",
      entrada=e.ProductoEntrada, salida=e.ProductoSalida, estado=201)
def crear_producto(datos):
    return producto_servicio.crear(datos)


@ruta(bp, "PUT", "/productos/<int:id_producto>", resumen="Modificar producto", roles=SOLO_ADMIN,
      entrada=e.ProductoEntrada, salida=e.ProductoSalida)
def editar_producto(id_producto, datos):
    return producto_servicio.editar(id_producto, datos)


@ruta(bp, "PATCH", "/productos/<int:id_producto>/estado", resumen="Habilitar o inhabilitar producto",
      roles=SOLO_ADMIN, entrada=CambioEstado, salida=e.ProductoSalida)
def cambiar_estado_producto(id_producto, datos):
    return producto_servicio.cambiar_estado(id_producto, datos.estado)


@ruta(bp, "GET", "/parametros", resumen="Consultar parámetros generales", salida=e.ParametroSalida)
def obtener_parametros():
    return parametro_servicio.obtener()


@ruta(bp, "PUT", "/parametros", resumen="Configurar parámetros generales", roles=SOLO_ADMIN,
      entrada=e.ParametroEntrada, salida=e.ParametroSalida)
def guardar_parametros(datos):
    return parametro_servicio.guardar(datos, usuario_actual().id_usuario)


@ruta(bp, "GET", "/auditoria", resumen="Consultar la bitácora de auditoría", roles=SOLO_ADMIN,
      consulta=e.AuditoriaFiltros, salida=e.AuditoriaSalida)
def consultar_auditoria(filtros):
    return auditoria_servicio.consultar(filtros)
