# Paso 2 de Alexander: base y Configuración

Responsable de la integración: Alexander Chuquipoma (`AlexChuquipoma`).
Fecha de verificación: 13 de diciembre de 2026.

## Procedencia y alcance

Se integraron los 25 archivos recibidos en `Parte_Alexander_paso_2.zip`, desde la carpeta
`Parte_Alexander/paso_2_base_y_configuracion/`. El material de base fue proporcionado para este paso;
la integración y las correcciones se realizaron con asistencia de ChatGPT (Codex), declarada en
[el registro de IA](uso_ia_alexander.md).

El paso incluye el arranque de Flask, SQLite, transacciones, utilidades comunes, seguridad,
documentación OpenAPI, datos de demostración y el módulo de Configuración. Se creó `.gitignore`
para excluir el entorno virtual, cachés, configuración local e `instance/`.

## Trabajo realizado

| Bloque del paso | Resultado |
|---|---|
| Base del proyecto | Fábrica de aplicación, conexión, transacciones, dependencias y carga de datos |
| Componentes comunes | Seguridad, errores, esquemas, repositorio base, utilidades y Swagger |
| Persistencia de Configuración | Entidades, tablas e implementación de repositorios |
| Negocio de Configuración | Validaciones, gestión de usuarios, catálogo, parámetros y auditoría |
| API y verificación | Controladores REST, pruebas y documentación de esta integración |

## Servicios disponibles

Todas las rutas siguientes empiezan con `/api`.

| Función | Métodos y rutas |
|---|---|
| Sesión | `POST /auth/login`, `POST /auth/logout`, `GET /auth/perfil` |
| Usuarios | `GET /usuarios`, `POST /usuarios`, `PUT /usuarios/{id_usuario}`, `PATCH /usuarios/{id_usuario}/estado` |
| Categorías | `GET /categorias`, `POST /categorias`, `PUT /categorias/{id_categoria}` |
| Productos | `GET /productos`, `GET /productos/{id_producto}`, `GET /productos/codigo/{codigo}`, `POST /productos`, `PUT /productos/{id_producto}`, `PATCH /productos/{id_producto}/estado` |
| Parámetros | `GET /parametros`, `PUT /parametros` |
| Auditoría | `GET /auditoria` |

Son 19 operaciones. El inicio de sesión es público; los demás servicios requieren token.
La administración de usuarios, categorías, productos y parámetros, y la consulta de auditoría,
aplican los permisos indicados en Swagger; los roles sin permisos reciben HTTP 403.

## Correcciones verificadas

1. El esquema general recortaba espacios de las contraseñas al crear y editar usuarios, mientras
   que el inicio de sesión los conservaba. Se aplicó `StringConstraints(strip_whitespace=False)`
   al tipo de contraseña. La prueba comprueba tanto el alta como el cambio de contraseña.
2. Al desactivar y reactivar una cuenta podía volver a usarse un token anterior. Ahora cada cambio
   real de estado incrementa `version_token`; al reactivar se exige iniciar una sesión nueva.

Ambas pruebas fallaron con el código recibido y pasaron después de las correcciones.

## Resultados

Verificación en Windows con Python 3.12 y entorno virtual local:

```text
.venv\Scripts\python -m pytest -q
15 passed

.venv\Scripts\python -m pip check
No broken requirements found.
```

Las 13 pruebas recibidas cubren permisos, credenciales, usuarios, contraseñas con hash y sal,
catálogo, parámetros, errores, respaldo y documentación OpenAPI. Se añadieron las dos regresiones
descritas arriba. No se midió cobertura de código.

Se cargaron datos ficticios con `semilla.py` y se probó el servidor por HTTP: `/docs` respondió 200,
`/openapi.json` devolvió OpenAPI 3.1.0 con 19 operaciones, el administrador pudo iniciar y cerrar
sesión, y las consultas devolvieron tres usuarios y cuatro productos de demostración. La prueba
automatizada también comprueba que las referencias de los esquemas OpenAPI estén resueltas.
La inspección visual de Swagger no se completó porque el navegador estaba en uso; su HTML y la
especificación sí se verificaron por HTTP.

## Pendientes del grupo

- Incorporar los PDF originales de la SRS y la SDD y contrastarlos con la implementación.
- Integrar Proveedores, Inventario, Caja, Clientes, Ventas y Reportes en los pasos siguientes.
- Actualizar la trazabilidad con los resultados reales de esos módulos.
- Preparar el PDF académico final y las declaraciones de IA de cada integrante.

El paso 2 no equivale a la aplicación completa del grupo.
