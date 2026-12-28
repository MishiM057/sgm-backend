# Bitácora T02.04 — Josseline Tenecota (Caja y Reportes)

## Prompts y respuestas clave
- Inspección de funciones en `app.modulos.caja.servicio` (`ahora`, `transaccion`) y `app.modulos.reportes.exportador` (`_celda_segura`, `_numero`, `a_csv`, `a_pdf`).
- Redacción de pruebas unitarias en `tests/unit/test_josseline_caja.py` y `tests/unit/test_josseline_reportes.py` para arqueo, montos inválidos y neutralización CSV.

## Revisión crítica
La IA agilizó la inspección de símbolos, la estructura de `tests/unit/` y el flujo de cobertura en `.venv`. Sin embargo, exigió verificación directa: fue necesario forzar el intérprete de `.venv` frente a Anaconda, depurar `.coverage` y `coverage.json` antes de publicar y contrastar nombres reales de funciones antes de fijar aserciones. Como limitación, las pruebas unitarias sobre helpers no sustituyen pruebas de integración con base de datos ni permisos de controlador, por lo que conviene validarlas junto con `tests/test_caja.py` y `tests/test_reportes.py` antes de cerrar la entrega.
