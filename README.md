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
repositorio contiene el backend, desarrollado a partir de la Especificación de Requerimientos
([SRS, T02.01](docs/SRS_T02_01.pdf)) y de la Descripción de Diseño ([SDD, T02.02](docs/SDD_T02_02.pdf)).

Siguiendo la decisión DA-01 de la SDD, se implementa como un monolito modular en capas
(modelo, repositorio, servicio y controlador) con siete módulos: Configuración, Proveedores,
Inventario, Caja, Clientes, Ventas y Reportes. Los servicios se publican como API REST documentada
con Swagger/OpenAPI.

- [Trazabilidad de requerimientos](docs/requerimientos.md)
- [Decisiones de diseño](docs/diseno.md)

## Tecnologías

Python 3.10+, Flask, Pydantic, SQLite, PyJWT, ReportLab y pytest.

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

```
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python semilla.py
.venv\Scripts\python run.py
```

Documentación Swagger: http://127.0.0.1:5000/docs

Usuarios de prueba: `admin` / `Admin.2026`, `cajero` / `Cajero.2026`, `bodega` / `Bodega.2026`.

Pruebas: `.venv\Scripts\python -m pytest`
