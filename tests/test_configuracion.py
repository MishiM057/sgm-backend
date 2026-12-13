"""Pruebas de la base, RF-01, RF-02, RF-03, RNF-02 y RNF-04."""
import sqlite3

from tests.conftest import CLAVE, PARAMETROS

USUARIO = {
    "nombres": "Persona Nueva", "cedula": "0100000033", "nombre_usuario": "nuevo",
    "rol": "CAJERO", "contrasena": CLAVE,
}


def test_rf01_cajero_no_accede_a_configuracion(api):
    api.error(403, "GET", "/usuarios", "cajero")
    api.error(403, "PUT", "/parametros", "cajero", PARAMETROS)
    api.error(401, "GET", "/usuarios", None)


def test_rf01_credenciales_incorrectas(api):
    api.error(401, "POST", "/auth/login", None, {"nombre_usuario": "admin", "contrasena": "otra"})
    api.error(401, "POST", "/auth/login", None, {"nombre_usuario": "nadie", "contrasena": "otra"})


def test_rf01_crear_y_desactivar_usuario(api):
    creado = api.ok("POST", "/usuarios", json=USUARIO)[0]
    assert "contrasena" not in creado and "contrasena_hash" not in creado
    assert api.ok("GET", "/auth/perfil", "nuevo")[0]["rol"] == "CAJERO"

    api.ok("PATCH", f"/usuarios/{creado['id_usuario']}/estado", json={"estado": "INACTIVO"})
    api.error(401, "GET", "/auth/perfil", "nuevo")  # El token anterior deja de servir


def test_rf01_datos_unicos_y_validos(api):
    assert api.error(422, "POST", "/usuarios", json=USUARIO | {"cedula": "0100000030"})["campo"] == "cedula"
    assert api.error(409, "POST", "/usuarios", json=USUARIO | {"cedula": "0100000009"})["campo"] == "cedula"
    repetido = USUARIO | {"nombre_usuario": "ADMIN"}
    assert api.error(409, "POST", "/usuarios", json=repetido)["campo"] == "nombre_usuario"


def test_rf01_siempre_queda_un_administrador(api):
    yo = api.ok("GET", "/auth/perfil")[0]
    api.error(409, "PATCH", f"/usuarios/{yo['id_usuario']}/estado", json={"estado": "INACTIVO"})
    cambio = {k: yo[k] for k in ("nombres", "cedula", "nombre_usuario")} | {"rol": "CAJERO"}
    api.error(409, "PUT", f"/usuarios/{yo['id_usuario']}", json=cambio)


def test_rf01_cerrar_sesion_invalida_el_token(api):
    api.ok("POST", "/auth/logout", "cajero")
    api.error(401, "GET", "/auth/perfil", "cajero")


def test_rf01_conserva_espacios_en_contrasenas_al_crear_y_editar(api):
    clave_inicial = f" {CLAVE} "
    creado = api.ok("POST", "/usuarios", json=USUARIO | {"contrasena": clave_inicial})[0]
    credenciales = {"nombre_usuario": "nuevo", "contrasena": clave_inicial}
    api.ok("POST", "/auth/login", None, credenciales)
    api.error(401, "POST", "/auth/login", None, credenciales | {"contrasena": CLAVE})

    clave_nueva = " Otra.Prueba1 "
    api.ok("PUT", f"/usuarios/{creado['id_usuario']}",
           json=USUARIO | {"contrasena": clave_nueva})
    api.ok("POST", "/auth/login", None, credenciales | {"contrasena": clave_nueva})
    api.error(401, "POST", "/auth/login", None, credenciales)
    api.error(401, "POST", "/auth/login", None,
              credenciales | {"contrasena": clave_nueva.strip()})


def test_rf01_reactivar_usuario_no_recupera_sesion_anterior(api):
    creado = api.ok("POST", "/usuarios", json=USUARIO)[0]
    api.ok("GET", "/auth/perfil", "nuevo")
    ruta = f"/usuarios/{creado['id_usuario']}/estado"
    api.ok("PATCH", ruta, json={"estado": "INACTIVO"})
    api.ok("PATCH", ruta, json={"estado": "ACTIVO"})

    api.error(401, "GET", "/auth/perfil", "nuevo")
    api.tokens.pop("nuevo")
    assert api.ok("GET", "/auth/perfil", "nuevo")[0]["id_usuario"] == creado["id_usuario"]


def test_rnf02_la_contrasena_se_guarda_con_hash_y_sal(app):
    with sqlite3.connect(app.config["BASE_DATOS"]) as conexion:
        hashes = [f[0] for f in conexion.execute("SELECT contrasena_hash FROM usuario")]
    assert all(CLAVE not in h for h in hashes)
    assert len(set(hashes)) == 3  # Misma clave, distinta sal


def test_rf02_codigo_duplicado(api, crear_producto):
    producto = crear_producto("7860000000010")
    repetido = {
        k: producto[k]
        for k in ("codigo_barras", "nombre", "id_categoria", "unidad_medida", "costo_unitario",
                  "precio_venta", "tarifa_iva", "stock_minimo", "perecible")
    }
    error = api.error(409, "POST", "/productos", json=repetido)
    assert error["campo"] == "codigo_barras"
    error = api.error(422, "POST", "/productos", json=repetido | {"codigo_barras": "7860000000019"})
    assert "EAN-13" in error["mensaje"]


def test_rf02_consultar_modificar_e_inhabilitar(api, crear_producto):
    producto = crear_producto("SKU-A", nombre="Queso fresco")
    crear_producto("SKU-B", nombre="Pan")
    assert [p["nombre"] for p in api.ok("GET", "/productos?texto=queso")] == ["Queso fresco"]
    assert api.ok("GET", "/productos/codigo/SKU-A")[0]["id_producto"] == producto["id_producto"]

    ruta = f"/productos/{producto['id_producto']}"
    campos = ("codigo_barras", "nombre", "id_categoria", "unidad_medida", "costo_unitario",
              "precio_venta", "tarifa_iva", "stock_minimo", "perecible")
    cambio = {c: producto[c] for c in campos} | {"precio_venta": 2.35}
    assert api.ok("PUT", ruta, json=cambio)[0]["precio_venta"] == 2.35
    api.ok("PATCH", ruta + "/estado", json={"estado": "INACTIVO"})
    assert [p["nombre"] for p in api.ok("GET", "/productos?estado=ACTIVO")] == ["Pan"]
    api.error(422, "PUT", ruta, json=cambio | {"stock_actual": 99})


def test_rf03_parametros(api):
    api.ok("PUT", "/parametros", json=PARAMETROS | {"porcentaje_iva": 12})
    assert api.ok("GET", "/parametros")[0]["porcentaje_iva"] == 12
    assert api.error(422, "PUT", "/parametros", json=PARAMETROS | {"ruc": "123"})["campo"] == "ruc"


def test_errores_con_formato_estandar(api):
    r = api.cliente.post("/api/auth/login", data="no es json")
    assert r.status_code == 422 and r.json["errors"][0]["mensaje"]
    assert api.error(404, "GET", "/no-existe")["codigo"] == 404
    assert api.error(404, "GET", "/productos/999")["codigo"] == 404


def test_rnf04_respaldo_diario(app, api, tmp_path):
    respaldos = list((tmp_path / "respaldos").glob("sgm_*.db"))
    assert len(respaldos) == 1
    with sqlite3.connect(respaldos[0]) as copia:
        assert copia.execute("SELECT COUNT(*) FROM usuario").fetchone()[0] == 3


def test_swagger_documenta_todos_los_servicios(app):
    cliente = app.test_client()
    assert b"swagger-ui" in cliente.get("/docs").data
    documento = cliente.get("/openapi.json").json
    publicadas = [r for r in app.url_map.iter_rules() if r.rule.startswith("/api/")]
    assert sum(len(metodos) for metodos in documento["paths"].values()) == len(publicadas)

    def referencias(nodo):
        if isinstance(nodo, dict):
            for clave, valor in nodo.items():
                if clave == "$ref":
                    yield valor
                else:
                    yield from referencias(valor)
        elif isinstance(nodo, list):
            for valor in nodo:
                yield from referencias(valor)

    esquemas = {f"#/components/schemas/{n}" for n in documento["components"]["schemas"]}
    assert set(referencias(documento)) <= esquemas
