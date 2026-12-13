# Sistema de Gestión de Minimercado (SGM) - Backend

Universidad Politécnica Salesiana  
Carrera de Computación - Ingeniería de Software  
Tarea T02.03 - Grupo 10

## Integrantes

- Alexander Chuquipoma
- Sebastián Gómez
- Michelle Merchán
- Josseline Tenecota

## Contexto

El SGM es una aplicación de punto de venta y administración para un minimercado de abarrotes. Este
repositorio contiene el backend, cuya referencia son la Especificación de Requerimientos
(SRS, T02.01) y la Descripción de Diseño (SDD, T02.02) del grupo. Los PDF de ambos documentos
están pendientes de incorporarse a `docs/`.

Siguiendo la decisión DA-01 de la SDD, se implementa como un monolito modular en capas
(modelo, repositorio, servicio y controlador) con siete módulos: Configuración, Proveedores,
Inventario, Caja, Clientes, Ventas y Reportes. Los servicios se publican como API REST documentada
con Swagger/OpenAPI.

- [Trazabilidad de requerimientos](docs/requerimientos.md)
- [Decisiones de diseño](docs/diseno.md)
- [Paso 2 de Alexander: alcance y verificación](docs/paso_2_alexander.md)
- [Declaración de uso de IA de Alexander](docs/uso_ia_alexander.md)

## Estado de integración

El paso 2 incorpora la base del proyecto y el módulo de Configuración, con 19 operaciones REST
y 15 pruebas automatizadas aprobadas. Proveedores, Inventario, Caja, Clientes, Ventas y Reportes
se integrarán en los siguientes pasos del grupo. La tabla de requerimientos muestra el plan global;
los servicios de los módulos pendientes todavía no están disponibles.

## Tecnologías

Python 3.10+, Flask, Pydantic, SQLite, PyJWT, ReportLab y pytest. Paso 2 verificado con Python 3.12.

## Estructura

```
app/
  __init__.py          Creación de la aplicación y registro de módulos
  database.py          Conexión, transacciones y respaldo diario
  comun/               Seguridad, manejo de errores, Swagger y repositorio base
  modulos/<modulo>/
    modelo.py          Entidades
    repositorio.py     Acceso a datos
    servicio.py        Reglas de negocio
    controlador.py     Servicios REST
    esquemas.py        Validación de datos de entrada y salida
    esquema.sql        Tablas del módulo
tests/                 Pruebas por módulo
docs/                  SRS, SDD, trazabilidad y diseño
```

## Ejecución

Desde la carpeta `sgm-backend`, en Windows:

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python semilla.py
.venv\Scripts\python run.py
```

Documentación Swagger: http://127.0.0.1:5000/docs

Especificación OpenAPI: http://127.0.0.1:5000/openapi.json. Swagger UI carga sus recursos desde
un CDN y requiere conexión a Internet.

Usuarios de demostración: `admin` / `Admin.2026`, `cajero` / `Cajero.2026`, `bodega` / `Bodega.2026`.
Son cuentas ficticias para uso local. `semilla.py` no vuelve a cargar datos si ya existen usuarios.

Para probar servicios protegidos en Swagger, ejecutar `POST /api/auth/login` y copiar
`data[0].token` en **Authorize**. Se debe pegar solo el token, sin el prefijo `Bearer`.

La base, los respaldos y la clave JWT local se crean en `instance/`, excluida de Git junto
con el entorno virtual. Para cambiar las rutas o la clave se pueden definir `SGM_BASE_DATOS`,
`SGM_RESPALDOS` y `SGM_CLAVE_JWT` antes de iniciar la aplicación.

Pruebas: `.venv\Scripts\python -m pytest`
