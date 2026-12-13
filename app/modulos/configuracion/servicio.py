"""Reglas de negocio de Configuración (RF-01, RF-02, RF-03) y bitácora (RNF-02)."""
from app.comun.errores import AccesoDenegado, DatoInvalido, ErrorNegocio, NoAutenticado, NoEncontrado
from app.comun.seguridad import ADMINISTRADOR, crear_token, generar_hash, verificar_hash
from app.comun.utilidades import ahora, validar_cantidad
from app.database import transaccion
from app.modulos.configuracion.modelo import Auditoria, Categoria, Parametro, Producto, Usuario
from app.modulos.configuracion.repositorio import (
    AuditoriaRepositorio,
    CategoriaRepositorio,
    ParametroRepositorio,
    ProductoRepositorio,
    UsuarioRepositorio,
)


class AuditoriaServicio:
    def __init__(self, repositorio: AuditoriaRepositorio):
        self.repositorio = repositorio

    def registrar(self, id_usuario: int, operacion: str, descripcion: str) -> None:
        self.repositorio.guardar(Auditoria(id_usuario, operacion, ahora(), descripcion))

    def consultar(self, filtros) -> list[Auditoria]:
        return self.repositorio.buscar(
            filtros.desde, filtros.hasta, filtros.operacion, filtros.limite, filtros.desplazamiento
        )


class UsuarioServicio:
    # Se compara contra este hash cuando el usuario no existe, para que la
    # respuesta tarde lo mismo y no revele qué nombres de usuario son reales.
    _HASH_FICTICIO = generar_hash("usuario-inexistente")

    def __init__(self, repositorio: UsuarioRepositorio, auditoria: AuditoriaServicio):
        self.repositorio = repositorio
        self.auditoria = auditoria

    def _verificar(self, nombre_usuario: str, contrasena: str) -> Usuario | None:
        usuario = self.repositorio.buscar_uno(nombre_usuario=nombre_usuario)
        hash_guardado = usuario.contrasena_hash if usuario else self._HASH_FICTICIO
        correcta = verificar_hash(hash_guardado, contrasena)
        return usuario if usuario and correcta and usuario.estado == "ACTIVO" else None

    def iniciar_sesion(self, datos) -> dict:
        usuario = self._verificar(datos.nombre_usuario, datos.contrasena)
        if usuario is None:
            raise NoAutenticado("Usuario o contraseña incorrectos.")
        return {
            "token": crear_token(usuario),
            "nombre_usuario": usuario.nombre_usuario,
            "rol": usuario.rol,
        }

    def cerrar_sesion(self, id_usuario: int) -> None:
        """Al cambiar la versión dejan de servir los tokens emitidos antes."""
        with transaccion():
            usuario = self.obtener(id_usuario)
            usuario.version_token += 1
            self.repositorio.guardar(usuario)

    def autorizar_administrador(self, usuario: Usuario, credenciales) -> Usuario:
        """Devuelve el Administrador que autoriza una operación sensible (RF-06 y RF-10)."""
        if usuario.rol == ADMINISTRADOR:
            return usuario
        if credenciales is None:
            raise AccesoDenegado("Se requiere la autorización de un Administrador.", "autorizacion")
        autorizador = self._verificar(credenciales.nombre_usuario, credenciales.contrasena)
        if autorizador is None or autorizador.rol != ADMINISTRADOR:
            raise AccesoDenegado("La autorización de Administrador no es válida.", "autorizacion")
        return autorizador

    def listar(self) -> list[Usuario]:
        return self.repositorio.listar()

    def obtener(self, id_usuario: int) -> Usuario:
        usuario = self.repositorio.buscar_por_id(id_usuario)
        if usuario is None:
            raise NoEncontrado("El usuario no existe.")
        return usuario

    def crear(self, datos, id_responsable: int | None = None) -> Usuario:
        with transaccion():
            self._validar_unicos(datos, None)
            usuario = self.repositorio.guardar(
                Usuario(
                    nombres=datos.nombres,
                    cedula=datos.cedula,
                    nombre_usuario=datos.nombre_usuario,
                    contrasena_hash=generar_hash(datos.contrasena),
                    rol=datos.rol,
                )
            )
            self.auditoria.registrar(
                id_responsable or usuario.id_usuario,
                "CREAR_USUARIO",
                f"Usuario {usuario.nombre_usuario} con rol {usuario.rol}",
            )
            return usuario

    def editar(self, id_usuario: int, datos, id_responsable: int) -> Usuario:
        with transaccion():
            usuario = self.obtener(id_usuario)
            self._validar_unicos(datos, id_usuario)
            if usuario.rol == ADMINISTRADOR and datos.rol != ADMINISTRADOR:
                self._exigir_otro_administrador(usuario)
            usuario.nombres = datos.nombres
            usuario.cedula = datos.cedula
            usuario.nombre_usuario = datos.nombre_usuario
            usuario.rol = datos.rol
            if datos.contrasena:
                usuario.contrasena_hash = generar_hash(datos.contrasena)
                usuario.version_token += 1
            self.repositorio.guardar(usuario)
            self.auditoria.registrar(id_responsable, "EDITAR_USUARIO", f"Usuario {usuario.nombre_usuario}")
            return usuario

    def cambiar_estado(self, id_usuario: int, estado: str, id_responsable: int) -> Usuario:
        with transaccion():
            usuario = self.obtener(id_usuario)
            if estado == "INACTIVO" and usuario.rol == ADMINISTRADOR:
                self._exigir_otro_administrador(usuario)
            if usuario.estado != estado:
                # Reactivar la cuenta no debe recuperar sesiones previas al cambio.
                usuario.version_token += 1
            usuario.estado = estado
            self.repositorio.guardar(usuario)
            self.auditoria.registrar(
                id_responsable, "ESTADO_USUARIO", f"Usuario {usuario.nombre_usuario}: {estado}"
            )
            return usuario

    def _validar_unicos(self, datos, id_propio: int | None) -> None:
        if self.repositorio.existe_otro("cedula", datos.cedula, id_propio):
            raise ErrorNegocio("Ya existe un usuario con esa cédula.", "cedula")
        if self.repositorio.existe_otro("nombre_usuario", datos.nombre_usuario, id_propio):
            raise ErrorNegocio("El nombre de usuario ya está en uso.", "nombre_usuario")

    def _exigir_otro_administrador(self, usuario: Usuario) -> None:
        activos = self.repositorio.listar(rol=ADMINISTRADOR, estado="ACTIVO")
        if not any(a.id_usuario != usuario.id_usuario for a in activos):
            raise ErrorNegocio("Debe quedar al menos un Administrador activo.")


class CategoriaServicio:
    def __init__(self, repositorio: CategoriaRepositorio):
        self.repositorio = repositorio

    def listar(self) -> list[Categoria]:
        return self.repositorio.listar()

    def obtener(self, id_categoria: int) -> Categoria:
        categoria = self.repositorio.buscar_por_id(id_categoria)
        if categoria is None:
            raise NoEncontrado("La categoría no existe.", "id_categoria")
        return categoria

    def crear(self, datos) -> Categoria:
        with transaccion():
            self._validar_nombre(datos.nombre, None)
            return self.repositorio.guardar(Categoria(datos.nombre, datos.descripcion))

    def editar(self, id_categoria: int, datos) -> Categoria:
        with transaccion():
            categoria = self.obtener(id_categoria)
            self._validar_nombre(datos.nombre, id_categoria)
            categoria.nombre, categoria.descripcion = datos.nombre, datos.descripcion
            return self.repositorio.guardar(categoria)

    def _validar_nombre(self, nombre: str, id_propio: int | None) -> None:
        if self.repositorio.existe_otro("nombre", nombre, id_propio):
            raise ErrorNegocio("Ya existe una categoría con ese nombre.", "nombre")


class ProductoServicio:
    def __init__(self, repositorio: ProductoRepositorio, categorias: CategoriaServicio):
        self.repositorio = repositorio
        self.categorias = categorias

    def buscar(self, filtros) -> list[Producto]:
        return self.repositorio.buscar(**filtros.model_dump())

    def obtener(self, id_producto: int) -> Producto:
        producto = self.repositorio.buscar_por_id(id_producto)
        if producto is None:
            raise NoEncontrado(f"El producto {id_producto} no existe.", "id_producto")
        return producto

    def obtener_por_codigo(self, codigo: str) -> Producto:
        producto = self.repositorio.buscar_por_codigo(codigo)
        if producto is None:
            raise NoEncontrado(f"No existe un producto con el código {codigo}.", "codigo")
        return producto

    def obtener_activo(self, id_producto: int) -> Producto:
        producto = self.obtener(id_producto)
        if producto.estado != "ACTIVO":
            raise ErrorNegocio(f"El producto '{producto.nombre}' está inhabilitado.", "id_producto")
        return producto

    def crear(self, datos) -> Producto:
        with transaccion():
            self._validar(datos, None)
            producto = self.repositorio.guardar(Producto(**datos.model_dump()))
            return self.obtener(producto.id_producto)

    def editar(self, id_producto: int, datos) -> Producto:
        """El stock no se edita aquí: solo cambia con recepciones, ventas y ajustes (RF-06)."""
        with transaccion():
            producto = self.obtener(id_producto)
            self._validar(datos, id_producto)
            if datos.unidad_medida != producto.unidad_medida and producto.stock_actual > 0:
                raise ErrorNegocio("No se puede cambiar la unidad de medida con stock.", "unidad_medida")
            for campo, valor in datos.model_dump().items():
                setattr(producto, campo, valor)
            self.repositorio.guardar(producto)
            return self.obtener(id_producto)

    def cambiar_estado(self, id_producto: int, estado: str) -> Producto:
        with transaccion():
            producto = self.obtener(id_producto)
            producto.estado = estado
            return self.repositorio.guardar(producto)

    def _validar(self, datos, id_propio: int | None) -> None:
        self.categorias.obtener(datos.id_categoria)
        if self.repositorio.existe_otro("codigo_barras", datos.codigo_barras, id_propio):
            raise ErrorNegocio("Ya existe un producto con ese código.", "codigo_barras")
        try:
            validar_cantidad(datos.stock_minimo, datos.unidad_medida, datos.nombre)
        except DatoInvalido as error:
            raise DatoInvalido(error.mensaje, "stock_minimo") from None


class ParametroServicio:
    def __init__(self, repositorio: ParametroRepositorio, auditoria: AuditoriaServicio):
        self.repositorio = repositorio
        self.auditoria = auditoria

    def obtener(self) -> Parametro:
        parametro = self.repositorio.obtener()
        if parametro is None:
            raise ErrorNegocio("Primero se deben configurar los parámetros generales del local.")
        return parametro

    def guardar(self, datos, id_responsable: int) -> Parametro:
        with transaccion():
            parametro = self.repositorio.reemplazar(Parametro(**datos.model_dump()))
            self.auditoria.registrar(
                id_responsable, "PARAMETROS", f"IVA {parametro.porcentaje_iva} %, RUC {parametro.ruc}"
            )
            return parametro


# Instancias que usan los controladores y los demás módulos.
auditoria_servicio = AuditoriaServicio(AuditoriaRepositorio())
usuario_servicio = UsuarioServicio(UsuarioRepositorio(), auditoria_servicio)
categoria_servicio = CategoriaServicio(CategoriaRepositorio())
producto_servicio = ProductoServicio(ProductoRepositorio(), categoria_servicio)
parametro_servicio = ParametroServicio(ParametroRepositorio(), auditoria_servicio)
