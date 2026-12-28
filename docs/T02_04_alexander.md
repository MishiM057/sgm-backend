# T02.04 - Pruebas unitarias: aporte de Alexander Chuquipoma
**Grupo 10 | Sistema de Gestión de Minimercado (SGM)**

## Alcance

El aporte añade pruebas unitarias para Configuración, Seguridad y Utilidades. No sustituye las pruebas de integración de la T02.03 ni modifica la lógica del backend. Se trabaja con Python, pytest, unittest.mock y coverage.py. Los repositorios simulados permiten verificar reglas de negocio sin abrir SQLite; en seguridad se usa Flask únicamente para el contexto de petición, con tokens JWT reales y repositorio simulado.

## Casos relevantes

| Archivo de pruebas | Reglas verificadas |
| --- | --- |
| `tests/unit/test_alexander_utilidades.py` | Redondeo monetario con Decimal, cédula y RUC (estructura), EAN-13, dígitos ASCII y cantidades enteras/fraccionarias. |
| `tests/unit/test_alexander_seguridad.py` | Hash con sal, validación de contraseña exacta, firma, vigencia, identidad y versión del token, revocación y permisos. |
| `tests/unit/test_alexander_configuracion.py` | Usuarios duplicados, creación y edición, sesión, último administrador, auditoría, categorías, productos, stock mínimo, IVA y parámetros. |

Se comprueban resultados específicos, excepciones y sus campos, conservación de datos e interacciones con repositorios. Los datos son ficticios. Las pruebas del RUC de sociedades son de estructura, no de existencia ante el SRI.

## Ejecución (PowerShell)

Desde el proyecto que contiene el directorio `app`:

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements-dev.txt
.venv\Scripts\python -m coverage run -m pytest -q tests/unit/test_alexander_utilidades.py tests/unit/test_alexander_seguridad.py tests/unit/test_alexander_configuracion.py
.venv\Scripts\python -m coverage json -o coverage.json
.venv\Scripts\python scripts/cobertura_metodos.py coverage.json --archivos app/comun/utilidades.py app/comun/seguridad.py app/modulos/configuracion/servicio.py app/modulos/configuracion/modelo.py
.venv\Scripts\python -m coverage report --include="app/comun/utilidades.py,app/comun/seguridad.py,app/modulos/configuracion/servicio.py,app/modulos/configuracion/modelo.py"
```

Después de integrar todas las ramas del grupo:

```powershell
.venv\Scripts\python -m coverage erase
.venv\Scripts\python -m coverage run -m pytest -q
.venv\Scripts\python -m coverage report
.venv\Scripts\python -m coverage json -o coverage.json
.venv\Scripts\python scripts/cobertura_metodos.py coverage.json
.venv\Scripts\python -m coverage html
```

Abrir `htmlcov/index.html` en el navegador para consultar el informe. No subir el entorno virtual, la base de datos, .coverage o htmlcov al repositorio; conservar las evidencias necesarias para el informe.

## Declaración de uso de IA (borrador para revisión personal)

**Herramienta:** ChatGPT (asistente de código con ejecución de Python).

**Prompt real de esta interacción:** «Listo, ya le mande a mi grupo, ahora ya vas hacer mi parte?». El contexto previo delimita mi aporte a Configuración, Seguridad y Utilidades del SGM, usando pytest, mocks y cobertura.

**Respuesta obtenida:** Se generaron tres archivos de pruebas unitarias, la configuración de coverage.py, un script para contar métodos alcanzados y esta guía. Un fragmento real de la respuesta de código fue:

```python
@pytest.mark.parametrize("entrada, esperado", [
    ("10.005", "10.01"),
    ("10.004", "10.00"),
    ("-1.235", "-1.24"),
    ("0", "0.00"),
])
def test_redondeo_monetario(entrada, esperado):
    resultado = redondear(Decimal(entrada))
    assert resultado == Decimal(esperado)
    assert resultado.as_tuple().exponent == -2
```

**Revisión crítica propuesta por la IA (53 palabras, pendiente de revisión por Alexander):** La prueba verifica valores monetarios esperados y dos decimales, no solo que el resultado exista. En una copia desechable se sustituyó ROUND_HALF_UP por ROUND_HALF_EVEN; el caso 10.005 falló, lo que demuestra que detecta un error real de redondeo. No fue necesario corregir esa aserción. El código original se mantuvo intacto.

**Nota sobre honestidad académica:** La IA escribió y ejecutó las pruebas y realizó esta comprobación técnica. Alexander debe leerlas, reproducir los resultados y redactar su propia revisión crítica de máximo 100 palabras. Debe declarar también los demás usos de IA que realice, incluidos el análisis inicial del deber, diagnóstico del repositorio y propuesta de distribución. No presentar como propia una revisión que no haya realizado.

## Comprobación de calidad mediante una mutación controlada

En una copia independiente se cambió temporalmente el modo de redondeo. Se esperaba un fallo en el caso de 10.005 y se obtuvo la diferencia Decimal('10.00') frente a Decimal('10.01'). Resultado: 1 prueba fallida y 3 aprobadas del conjunto de redondeo. El código que se entrega no contiene la mutación.


## Resultados obtenidos en la copia local

| Métrica | Pruebas unitarias de Alexander (alcance: 4 archivos de negocio) | Suite integrada de referencia |
| --- | ---: | ---: |
| Pruebas aprobadas | 75 | 145 (70 anteriores + 75 nuevas) |
| Métodos alcanzados | 30/35 = 85,71 % | 158/161 = 98,14 % |
| Funciones y métodos alcanzados | 41/47 = 87,23 % | 265/282 = 93,97 % |
| Cobertura de líneas | 290/308 = 94,16 % | 2502/2583 = 96,86 % |
| Cobertura de ramas | 51/62 = 82,26 % | 333/370 = 90,00 % |

El alcance de las cuatro unidades es `app/comun/utilidades.py`, `app/comun/seguridad.py`, `app/modulos/configuracion/servicio.py` y `app/modulos/configuracion/modelo.py`. Los esquemas también se ejercitan mediante las pruebas, pero no se contabilizan en esa métrica delimitada. El conteo de métodos incluye constructores y propiedades y exige al menos una línea ejecutada en su cuerpo; no es equivalente a afirmar que toda su lógica se comprobó. El reporte completo corresponde a la unión local de main y feature/ventas; no demuestra cobertura en GitHub hasta que el grupo integre las ramas y ejecute sus propias pruebas. Estas primeras mediciones se obtuvieron antes de publicar el aporte.

## Verificación antes de publicar el aporte en GitHub

Se reprodujo localmente el estado de la rama main en el commit `67a803445c9bebd1b390e235bf135a46b566553a`, que ya incluye las pruebas de otros integrantes. Se añadieron exclusivamente los archivos del aporte de Alexander, sin modificar código del backend ni pruebas ajenas.

- Pruebas unitarias de Alexander: 75 aprobadas.
- Suite conjunta: 220 aprobadas (145 existentes en la rama + 75 nuevas), sin fallos.
- Métodos alcanzados: 158/161 (98,14 %).
- Funciones y métodos alcanzados: 266/282 (94,33 %).
- Cobertura de líneas: 2520/2583 (97.56 %).
- Cobertura de ramas: 351/370 (94.86 %).

La medición fue ejecutada localmente con apoyo de IA sobre esa revisión, no por un flujo de GitHub Actions. La solicitud de publicación fue: «quiero que subas mi aporte a github porque mis compañers ya han hecho lo suyo». Se mantiene pendiente la revisión crítica personal del estudiante.
