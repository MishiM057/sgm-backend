"""T02.04 - Reglas de negocio de Configuración con mocks, sin SQLite."""
from contextlib import nullcontext
from decimal import Decimal
from unittest.mock import Mock, create_autospec

import pytest
from pydantic import ValidationError

from app.comun.errores import AccesoDenegado, DatoInvalido, ErrorNegocio, NoAutenticado
from app.modulos.configuracion import servicio as s
from app.modulos.configuracion.esquemas import (
    CategoriaEntrada, Credenciales, ParametroEntrada, ProductoEntrada,
    UsuarioCrear, UsuarioEditar,
)
from app.modulos.configuracion.modelo import Categoria, Producto, Usuario
from app.modulos.configuracion.repositorio import (
    CategoriaRepositorio, ParametroRepositorio, ProductoRepositorio, UsuarioRepositorio,
)


@pytest.fixture(autouse=True)
def sin_transaccion_real(monkeypatch):
    monkeypatch.setattr(s, "transaccion", nullcontext)


@pytest.fixture
def datos_usuario():
    return {"nombres": "Usuario Prueba", "cedula": "0100000009",
            "nombre_usuario": "prueba", "rol": "ADMINISTRADOR",
            "contrasena": "Clave.Ficticia1"}


@pytest.fixture
def usuarios(datos_usuario):
    repo = create_autospec(UsuarioRepositorio, instance=True)
    auditoria = create_autospec(s.AuditoriaServicio, instance=True)
    usuario = Usuario(datos_usuario["nombres"], datos_usuario["cedula"],
                      datos_usuario["nombre_usuario"], "hash-de-prueba", "ADMINISTRADOR",
                      version_token=2, id_usuario=7)
    repo.buscar_por_id.return_value = usuario
    repo.buscar_uno.return_value = usuario
    repo.existe_otro.return_value = False
    repo.guardar.side_effect = lambda entidad: entidad
    return s.UsuarioServicio(repo, auditoria), repo, auditoria, usuario


@pytest.mark.parametrize("campo", ["cedula", "nombre_usuario"])
def test_usuario_duplicado_no_se_guarda(usuarios, datos_usuario, campo):
    servicio, repo, auditoria, _ = usuarios
    repo.existe_otro.side_effect = lambda columna, valor, id_propio: columna == campo
    with pytest.raises(ErrorNegocio) as error:
        servicio.crear(UsuarioCrear(**datos_usuario), 8)
    assert error.value.campo == campo
    repo.guardar.assert_not_called()
    auditoria.registrar.assert_not_called()


def test_creacion_guarda_hash_y_registra_auditoria(usuarios, datos_usuario, monkeypatch):
    servicio, repo, auditoria, _ = usuarios
    hash_falso = Mock(return_value="hash-controlado")
    monkeypatch.setattr(s, "generar_hash", hash_falso)
    nuevo = servicio.crear(UsuarioCrear(**datos_usuario), 8)
    assert nuevo.nombre_usuario == "prueba"
    assert nuevo.contrasena_hash == "hash-controlado"
    assert nuevo.contrasena_hash != datos_usuario["contrasena"]
    assert nuevo.rol == "ADMINISTRADOR"
    hash_falso.assert_called_once_with(datos_usuario["contrasena"])
    repo.guardar.assert_called_once_with(nuevo)
    auditoria.registrar.assert_called_once_with(8, "CREAR_USUARIO",
                                               "Usuario prueba con rol ADMINISTRADOR")


def test_no_se_puede_desactivar_al_ultimo_administrador(usuarios):
    servicio, repo, auditoria, usuario = usuarios
    repo.listar.return_value = [usuario]
    with pytest.raises(ErrorNegocio, match="al menos un Administrador activo"):
        servicio.cambiar_estado(7, "INACTIVO", 8)
    assert usuario.estado == "ACTIVO"
    assert usuario.version_token == 2
    repo.guardar.assert_not_called()
    auditoria.registrar.assert_not_called()


def test_desactivar_y_reactivar_revoca_las_sesiones(usuarios):
    servicio, repo, auditoria, usuario = usuarios
    otro = Usuario("Otro Admin", "0100000017", "otro", "hash", "ADMINISTRADOR", id_usuario=8)
    repo.listar.return_value = [usuario, otro]
    assert servicio.cambiar_estado(7, "INACTIVO", 8).version_token == 3
    assert usuario.estado == "INACTIVO"
    assert servicio.cambiar_estado(7, "ACTIVO", 8).version_token == 4
    assert usuario.estado == "ACTIVO"
    assert repo.guardar.call_count == 2
    assert auditoria.registrar.call_count == 2


def test_cambiar_contrasena_incrementa_version(usuarios, datos_usuario, monkeypatch):
    servicio, repo, _, usuario = usuarios
    monkeypatch.setattr(s, "generar_hash", Mock(return_value="hash-nuevo"))
    editado = servicio.editar(7, UsuarioEditar(**(datos_usuario | {"contrasena": "Nueva.Clave1"})), 8)
    assert editado.contrasena_hash == "hash-nuevo"
    assert usuario.version_token == 3
    repo.guardar.assert_called_once_with(usuario)


def test_cerrar_sesion_incrementa_version_y_guarda(usuarios):
    servicio, repo, _, usuario = usuarios
    servicio.cerrar_sesion(7)
    assert usuario.version_token == 3
    repo.guardar.assert_called_once_with(usuario)


@pytest.mark.parametrize("caso", ["incorrecta", "inexistente", "inactivo"])
def test_inicio_sesion_rechaza_credenciales(usuarios, monkeypatch, caso):
    servicio, repo, _, usuario = usuarios
    if caso == "inexistente":
        repo.buscar_uno.return_value = None
    if caso == "inactivo":
        usuario.estado = "INACTIVO"
    monkeypatch.setattr(s, "verificar_hash", Mock(return_value=caso != "incorrecta"))
    emitir = Mock()
    monkeypatch.setattr(s, "crear_token", emitir)
    with pytest.raises(NoAutenticado):
        servicio.iniciar_sesion(Credenciales(nombre_usuario="prueba", contrasena="clave"))
    emitir.assert_not_called()


def test_inicio_sesion_devuelve_identidad_y_token(usuarios, monkeypatch):
    servicio, repo, _, usuario = usuarios
    monkeypatch.setattr(s, "verificar_hash", Mock(return_value=True))
    emitir = Mock(return_value="token-controlado")
    monkeypatch.setattr(s, "crear_token", emitir)
    resultado = servicio.iniciar_sesion(Credenciales(nombre_usuario="prueba", contrasena="clave"))
    assert resultado == {"token": "token-controlado", "nombre_usuario": "prueba",
                         "rol": "ADMINISTRADOR"}
    emitir.assert_called_once_with(usuario)
    repo.buscar_uno.assert_called_once_with(nombre_usuario="prueba")


def test_cajero_no_puede_autorizar_sin_credenciales(usuarios):
    servicio, repo, _, usuario = usuarios
    usuario.rol = "CAJERO"
    with pytest.raises(AccesoDenegado) as error:
        servicio.autorizar_administrador(usuario, None)
    assert error.value.campo == "autorizacion"
    repo.buscar_uno.assert_not_called()


def test_categoria_duplicada_no_se_guarda():
    repo = create_autospec(CategoriaRepositorio, instance=True)
    repo.existe_otro.return_value = True
    with pytest.raises(ErrorNegocio) as error:
        s.CategoriaServicio(repo).crear(CategoriaEntrada(nombre="Lácteos"))
    assert error.value.campo == "nombre"
    repo.guardar.assert_not_called()


@pytest.fixture
def datos_producto():
    return {"id_categoria": 1, "codigo_barras": "SKU-1", "nombre": "Arroz",
            "unidad_medida": "UNIDAD", "costo_unitario": Decimal("0.80"),
            "precio_venta": Decimal("1.25"), "tarifa_iva": "GENERAL",
            "stock_minimo": Decimal("5"), "perecible": False}


@pytest.fixture
def productos(datos_producto):
    repo = create_autospec(ProductoRepositorio, instance=True)
    categorias = create_autospec(s.CategoriaServicio, instance=True)
    categorias.obtener.return_value = Categoria("Alimentos", id_categoria=1)
    producto = Producto(**datos_producto, id_producto=2, stock_actual=Decimal("10"))
    repo.buscar_por_id.return_value = producto
    repo.existe_otro.return_value = False
    return s.ProductoServicio(repo, categorias), repo, producto


def test_codigo_producto_duplicado(productos, datos_producto):
    servicio, repo, _ = productos
    repo.existe_otro.return_value = True
    with pytest.raises(ErrorNegocio) as error:
        servicio.crear(ProductoEntrada(**datos_producto))
    assert error.value.campo == "codigo_barras"
    repo.guardar.assert_not_called()


def test_stock_minimo_fraccionario_no_vale_para_unidades(productos, datos_producto):
    servicio, repo, _ = productos
    entrada = ProductoEntrada(**(datos_producto | {"stock_minimo": Decimal("1.5")}))
    with pytest.raises(DatoInvalido) as error:
        servicio.crear(entrada)
    assert error.value.campo == "stock_minimo"
    repo.guardar.assert_not_called()


def test_no_cambiar_unidad_si_hay_stock(productos, datos_producto):
    servicio, repo, producto = productos
    entrada = ProductoEntrada(**(datos_producto | {"unidad_medida": "KILOGRAMO"}))
    with pytest.raises(ErrorNegocio) as error:
        servicio.editar(2, entrada)
    assert error.value.campo == "unidad_medida"
    assert producto.unidad_medida == "UNIDAD"
    assert producto.stock_actual == Decimal("10")
    repo.guardar.assert_not_called()


@pytest.mark.parametrize("stock, esperado", [("4", True), ("5", True), ("6", False)])
def test_alerta_stock_minimo_incluye_limite(datos_producto, stock, esperado):
    producto = Producto(**datos_producto, stock_actual=Decimal(stock))
    assert producto.bajo_stock is esperado


@pytest.mark.parametrize("tarifa, esperado", [("GENERAL", "15"), ("CERO", "0")])
def test_porcentaje_iva_segun_tarifa(datos_producto, tarifa, esperado):
    producto = Producto(**(datos_producto | {"tarifa_iva": tarifa}))
    assert producto.porcentaje_iva(Decimal("15")) == Decimal(esperado)


def test_parametros_ausentes_impiden_operacion():
    repo = create_autospec(ParametroRepositorio, instance=True)
    repo.obtener.return_value = None
    auditoria = create_autospec(s.AuditoriaServicio, instance=True)
    with pytest.raises(ErrorNegocio, match="configurar los parámetros"):
        s.ParametroServicio(repo, auditoria).obtener()


def test_parametros_rechazan_iva_fuera_de_rango():
    with pytest.raises(ValidationError) as error:
        ParametroEntrada(nombre_comercial="Local Prueba", razon_social="Local Prueba",
                         ruc="0190000001001", direccion="Calle de prueba",
                         porcentaje_iva=101, monto_max_consumidor_final=50, secuencial_inicial=1)
    assert error.value.errors()[0]["loc"] == ("porcentaje_iva",)


def test_autoriza_operacion_con_otro_administrador(usuarios, monkeypatch):
    servicio, repo, _, administrador = usuarios
    cajero = Usuario("Cajero", "0100000017", "cajero", "hash", "CAJERO", id_usuario=8)
    monkeypatch.setattr(s, "verificar_hash", Mock(return_value=True))
    credenciales = Credenciales(nombre_usuario="prueba", contrasena="clave")
    assert servicio.autorizar_administrador(cajero, credenciales) is administrador
    repo.buscar_uno.assert_called_once_with(nombre_usuario="prueba")


def test_categoria_nueva_conserva_nombre_y_descripcion():
    repo = create_autospec(CategoriaRepositorio, instance=True)
    repo.existe_otro.return_value = False
    repo.guardar.side_effect = lambda categoria: categoria
    categoria = s.CategoriaServicio(repo).crear(CategoriaEntrada(nombre="Lácteos", descripcion="Refrigerados"))
    assert (categoria.nombre, categoria.descripcion) == ("Lácteos", "Refrigerados")
    repo.guardar.assert_called_once_with(categoria)


def test_editar_categoria_excluye_su_propio_id_de_duplicados():
    repo = create_autospec(CategoriaRepositorio, instance=True)
    repo.buscar_por_id.return_value = Categoria("Lácteos", id_categoria=1)
    repo.existe_otro.return_value = False
    repo.guardar.side_effect = lambda categoria: categoria
    editada = s.CategoriaServicio(repo).editar(1, CategoriaEntrada(nombre="Lácteos", descripcion="Nuevo"))
    assert (editada.id_categoria, editada.nombre, editada.descripcion) == (1, "Lácteos", "Nuevo")
    repo.existe_otro.assert_called_once_with("nombre", "Lácteos", 1)


def test_categoria_inexistente_devuelve_error():
    from app.comun.errores import NoEncontrado
    repo = create_autospec(CategoriaRepositorio, instance=True)
    repo.buscar_por_id.return_value = None
    with pytest.raises(NoEncontrado) as error:
        s.CategoriaServicio(repo).obtener(99)
    assert error.value.campo == "id_categoria"


def test_producto_inactivo_no_se_puede_utilizar(productos):
    servicio, repo, producto = productos
    producto.estado = "INACTIVO"
    with pytest.raises(ErrorNegocio) as error:
        servicio.obtener_activo(2)
    assert error.value.campo == "id_producto"
    repo.guardar.assert_not_called()


def test_editar_producto_conserva_stock_existente(productos, datos_producto):
    servicio, repo, producto = productos
    entrada = ProductoEntrada(**(datos_producto | {"precio_venta": Decimal("1.50")}))
    resultado = servicio.editar(2, entrada)
    assert resultado.precio_venta == Decimal("1.50")
    assert resultado.stock_actual == Decimal("10")
    repo.guardar.assert_called_once_with(producto)


def test_inhabilitar_producto_conserva_existencias(productos):
    servicio, repo, producto = productos
    repo.guardar.side_effect = lambda entidad: entidad
    resultado = servicio.cambiar_estado(2, "INACTIVO")
    assert resultado.estado == "INACTIVO"
    assert resultado.stock_actual == Decimal("10")
    repo.guardar.assert_called_once_with(producto)


def test_bitacora_registra_responsable_fecha_y_operacion(monkeypatch):
    from app.modulos.configuracion.repositorio import AuditoriaRepositorio
    repo = create_autospec(AuditoriaRepositorio, instance=True)
    monkeypatch.setattr(s, "ahora", lambda: "2026-12-28T10:00:00")
    s.AuditoriaServicio(repo).registrar(8, "CREAR_USUARIO", "Usuario prueba")
    guardado = repo.guardar.call_args.args[0]
    assert (guardado.id_usuario, guardado.operacion, guardado.fecha_hora, guardado.descripcion) == (
        8, "CREAR_USUARIO", "2026-12-28T10:00:00", "Usuario prueba"
    )


def test_guardar_parametros_registra_iva_ruc_y_responsable():
    repo = create_autospec(ParametroRepositorio, instance=True)
    repo.reemplazar.side_effect = lambda parametro: parametro
    auditoria = create_autospec(s.AuditoriaServicio, instance=True)
    entrada = ParametroEntrada(nombre_comercial="Local Prueba", razon_social="Local Prueba",
                               ruc="0190000001001", direccion="Calle de prueba",
                               porcentaje_iva=15, monto_max_consumidor_final=50, secuencial_inicial=1)
    resultado = s.ParametroServicio(repo, auditoria).guardar(entrada, 8)
    assert resultado.ruc == "0190000001001"
    assert resultado.porcentaje_iva == Decimal("15")
    assert resultado.moneda == "USD"
    repo.reemplazar.assert_called_once_with(resultado)
    auditoria.registrar.assert_called_once_with(8, "PARAMETROS", "IVA 15 %, RUC 0190000001001")
