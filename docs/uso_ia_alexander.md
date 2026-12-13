# Declaración de uso de IA: Alexander, paso 2

Herramienta utilizada en las interacciones siguientes: ChatGPT (Codex).
Fecha de integración: 13 de diciembre de 2026.

Este registro documenta la asistencia de esta conversación. El código de base se recibió en
`Parte_Alexander_paso_2.zip`; no se dispone del historial de su elaboración ni de posibles prompts
anteriores y no se atribuye su generación a esta conversación. Las respuestas de orientación se
resumen a continuación; para los cambios de código se incluyen fragmentos concretos y pruebas.

## Interacción 1: análisis de la tarea

**Prompt utilizado:** «analiza este trabajo», adjuntando la guía T02.03 en Word.

**Respuesta obtenida (resumen):** Se identificaron el backend por capas, Swagger/OpenAPI, el
repositorio colaborativo, el PDF individual, las conclusiones de 200 palabras y la declaración de
IA. Se explicó que la rúbrica asigna un punto a documentación, participación, servicios y uso de IA.

**Revisión crítica (menos de 100 palabras):** La respuesta interpretó la guía y distinguió una
plantilla de una entrega terminada. No generó código ni verificó la SRS o la SDD del grupo. Sus
conclusiones sobre requisitos deben contrastarse con esos documentos; no prueban que una
implementación cumpla la tarea.

## Interacción 2: explicación del flujo de Git

**Prompt utilizado (extracto literal):** «ya me invitarona su github y tengo que clonar verdad?»
y «solo explicame si entendiste y despues ya comenzamos», con el enlace del repositorio y las
capturas del paso 2.

**Respuesta obtenida (resumen):** Se explicó cómo clonar dentro de `proyecto-software`, qué
archivos correspondían a Alexander y cómo agruparlos en cinco commits. Se aclaró que `git add`
y `git commit` registran archivos existentes y que hacía falta recibir el código del paso.

**Revisión crítica (menos de 100 palabras):** La explicación fue una orientación basada en las
capturas. No ejecutó comandos ni creó archivos. La identidad, el acceso al repositorio y el estado
de la rama solo se comprobaron durante la integración posterior.

## Interacción 3: inspección del ZIP

**Prompt utilizado:** «a mi me pasaron esto tambien», adjuntando `Parte_Alexander_paso_2.zip`.

**Respuesta obtenida (resumen):** Se identificaron 25 archivos, Flask, SQLite, componentes
comunes, el módulo de Configuración y pruebas. Se detectó que faltaba `.gitignore`. Se indicó
expresamente que todavía no se habían ejecutado las pruebas.

**Revisión crítica (menos de 100 palabras):** La inspección confirmó la estructura del material
recibido y el alcance del paso. La existencia de pruebas no demostraba que pasaran ni que fueran
suficientes; esa verificación se realizó después. La estructura coincidía con las capas solicitadas,
pero la correspondencia completa con la SRS y la SDD seguía pendiente.

## Interacción 4: integración, revisión y correcciones

**Prompt utilizado:** «Bien, entonces realizalo todo por favor que quede bien».
El contexto fue el ZIP recibido y el flujo de integración explicado anteriormente.

**Respuesta obtenida (resultado técnico):** Se clonó el repositorio y se integró el ZIP. Se creó
`.gitignore`, se instalaron las dependencias en `.venv` y se ejecutaron las 13 pruebas originales.
La revisión detectó dos fallos adicionales; se escribieron pruebas que reprodujeron ambos y se
generaron los siguientes cambios antes de volver a ejecutar el conjunto.

Fragmento generado con IA en `app/modulos/configuracion/esquemas.py`:

```python
from pydantic import Field, StringConstraints, field_validator

Contrasena = Annotated[
    str,
    StringConstraints(strip_whitespace=False),
    Field(min_length=8, max_length=100, examples=["Clave.Segura1"]),
]
```

Fragmento generado con IA en `UsuarioServicio.cambiar_estado`, antes de asignar el nuevo estado:

```python
if usuario.estado != estado:
    # Reactivar la cuenta no debe recuperar sesiones previas al cambio.
    usuario.version_token += 1
usuario.estado = estado
```

También se generaron dos pruebas en `tests/test_configuracion.py`:

- `test_rf01_conserva_espacios_en_contrasenas_al_crear_y_editar`: comprueba que la contraseña
  exacta permite entrar y su versión recortada no, tanto al crear como al editar.
- `test_rf01_reactivar_usuario_no_recupera_sesion_anterior`: comprueba que el token antiguo
  recibe 401 después de reactivar y que un nuevo inicio de sesión funciona.

La asistencia incluyó la actualización del README, la descripción del diseño observado y el
registro de alcance y verificación del paso. El resultado fue de 15 pruebas aprobadas y
dependencias compatibles según `pip check`.

**Revisión crítica (menos de 100 palabras):** El código conserva la arquitectura: el esquema
valida datos y el servicio modifica la entidad dentro de una transacción. La revisión del material
recibido detectó el recorte indebido de contraseñas y la reutilización de tokens tras reactivar
cuentas. Se corrigieron ambos antes de integrar. Las dos pruebas fallaron antes y pasaron después;
el conjunto terminó con 15 aprobadas. Se comprobaron errores 401/403/404/409/422 y referencias
OpenAPI mediante las pruebas. La asistencia y la verificación automatizada no demuestran por sí
solas conformidad completa con los documentos formales pendientes.
