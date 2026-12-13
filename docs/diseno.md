# Diseño de la implementación integrada

Este documento describe el código disponible en el paso 2. La SDD formal de la T02.02 está
pendiente de incorporarse; esta descripción no sustituye ese documento ni confirma sus decisiones.

## Organización por capas

| Capa | Archivos | Responsabilidad |
|---|---|---|
| Controlador | `app/modulos/configuracion/controlador.py` | Publicar rutas HTTP y delegar las operaciones al servicio |
| Servicio | `app/modulos/configuracion/servicio.py` | Aplicar reglas de negocio, coordinar transacciones y registrar auditoría |
| Repositorio | `app/modulos/configuracion/repositorio.py` | Consultar y guardar entidades usando el repositorio común |
| Modelo | `app/modulos/configuracion/modelo.py` | Representar usuarios, categorías, productos, parámetros y auditoría |
| Validación | `app/modulos/configuracion/esquemas.py` | Definir entradas, filtros y salidas con Pydantic |
| Persistencia | `app/modulos/configuracion/esquema.sql` | Definir tablas, índices y restricciones de SQLite |

Una petición pasa por el decorador común `ruta`, que comprueba permisos y valida datos. El
controlador llama al servicio; este utiliza repositorios para acceder a la base. Los controladores
no contienen SQL. Las respuestas JSON utilizan `data` y `errors`, ambas listas.

## Componentes comunes

- `app/__init__.py` construye la aplicación y registra únicamente módulos que ya tienen controlador.
- `app/database.py` administra conexiones por contexto, transacciones y respaldos diarios.
- `app/comun/repositorio.py` contiene persistencia genérica con valores SQL parametrizados.
- `app/comun/seguridad.py` gestiona hashes de contraseña, tokens JWT y permisos por rol.
- `app/comun/errores.py` transforma fallos de validación, negocio y HTTP a respuestas uniformes.
- `app/comun/openapi.py` genera OpenAPI a partir de los controladores y publica `/docs`.

## Sesiones y datos

Las contraseñas se almacenan como hash con sal; los espacios de la contraseña se conservan al
crear, editar e iniciar sesión. Los tokens tienen vencimiento y una versión que se compara con
el usuario guardado. Cerrar sesión, cambiar contraseña o cambiar el estado de la cuenta invalida
sesiones anteriores. El rol y el estado se consultan en la base en cada petición protegida.

Las operaciones de escritura del módulo se coordinan mediante `transaccion()`. Los bloques
anidados se unen a la transacción existente; la transacción exterior confirma o revierte los cambios.
Las claves foráneas están activadas. Los servicios usan `Decimal` para dinero y cantidades.

El primer acceso HTTP del día genera un respaldo si no existe el archivo de esa fecha; se conservan
hasta 30 archivos. Esto no constituye una medición de disponibilidad del servicio.

## Integración posterior

Solo Configuración está incorporado. Los demás módulos deben seguir el mismo contrato de capas,
agregar su `esquema.sql` y sus pruebas, y comprobar el conjunto completo antes de integrarse. Los
helpers de pruebas de proveedores e inventario quedan preparados para esos pasos y no se ejecutan
en las pruebas actuales de Configuración.
