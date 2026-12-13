# Requerimientos y trazabilidad

El detalle completo corresponde a la SRS (T02.01), cuyo PDF está pendiente de incorporarse al
repositorio. Esta tabla recoge el plan de implementación y pruebas del grupo. Todas las rutas
empiezan con `/api`.

Estado tras integrar el paso 2: están disponibles Configuración (RF-01, RF-02 y RF-03), la
bitácora, el control de acceso y el respaldo diario de la base. Los módulos restantes y sus
archivos de prueba son previstos; aún no forman parte de esta versión. Los resultados de este
paso están en [la verificación de Alexander](paso_2_alexander.md). La correspondencia completa
con la SRS y la SDD queda pendiente de revisar cuando se incorporen los documentos originales.

## Funcionales

| RF | Requerimiento | Servicios principales | Prueba |
|---|---|---|---|
| RF-01 | Usuarios y perfiles | `/auth/login`, `/auth/logout`, `/usuarios` | `test_configuracion.py` |
| RF-02 | Catálogo de productos | `/productos`, `/categorias` | `test_configuracion.py` |
| RF-03 | Parámetros generales | `/parametros` | `test_configuracion.py`, `test_ventas.py` |
| RF-04 | Proveedores | `/proveedores` | `test_proveedores.py` |
| RF-05 | Órdenes e historial de compras | `/ordenes-compra` | `test_proveedores.py` |
| RF-06 | Control de stock | `/inventario/alertas`, `/inventario/ajustes`, `/inventario/movimientos` | `test_inventario.py`, `test_ventas.py` |
| RF-07 | Recepción de mercancía | `/recepciones`, `/inventario/lotes` | `test_inventario.py` |
| RF-08 | Etiquetas | `/inventario/etiquetas` | `test_inventario.py` |
| RF-09 | Registro de ventas | `/ventas/cotizar`, `/ventas` | `test_ventas.py` |
| RF-10 | Promociones y descuentos | `/promociones`, `/ventas` | `test_ventas.py` |
| RF-11 | Comprobantes | `/ventas/{id}/comprobante`, `/ventas/{id}/comprobante.pdf` | `test_ventas.py` |
| RF-12 | Control de caja | `/cajas/apertura`, `/cajas/actual/movimientos` | `test_caja.py`, `test_ventas.py` |
| RF-13 | Medios de pago | `/ventas` (cobro) y movimientos de caja | `test_ventas.py` |
| RF-14 | Arqueo y cierre | `/cajas/actual/arqueo`, `/cajas/actual/cierre` | `test_caja.py` |
| RF-15 | Clientes | `/clientes` | `test_clientes.py` |
| RF-16 | Compras y preferencias | `/clientes/{id}/ficha` | `test_ventas.py` |
| RF-17 | Reporte de inventario | `/reportes/inventario` | `test_reportes.py` |
| RF-18 | Reporte de ventas | `/reportes/ventas` | `test_reportes.py` |
| RF-19 | Informe de cierre | `/reportes/cierres` | `test_reportes.py` |
| RF-20 | Clientes frecuentes | `/reportes/clientes-frecuentes` | `test_reportes.py` |

## No funcionales

| RNF | Cómo se atiende en el backend |
|---|---|
| RNF-01 Rendimiento | Prueba automática: agregar un artículo con 3500 productos en menos de 500 ms |
| RNF-02 Seguridad y trazabilidad | Contraseñas con hash y sal. Anulaciones, descuentos manuales y ajustes en `/auditoria` |
| RNF-03 Integridad | Venta, pagos, inventario, caja y comprobante en una sola transacción. Hay pruebas de fallo y de cajas simultáneas |
| RNF-04 Disponibilidad y respaldos | Copia diaria automática con la primera petición del día en `instance/respaldos` (se conservan 30). El 99.5 % depende del despliegue y no se midió |
| RNF-05 Usabilidad | Se evaluará con la interfaz; no corresponde solo al backend |

## Fuera del alcance de esta entrega

- Pantallas y teclas rápidas (F1, F5, F12): pertenecen a la interfaz.
- Envío directo a la impresora por ESC/POS y apertura de la gaveta: el backend entrega el ticket en PDF de 80 mm.
- Autorización electrónica del SRI: el comprobante se entrega en JSON, pero no se firma ni se envía.

## Por confirmar (SRS 4.4)

- El IVA (15 %) y el límite de Consumidor Final (50 USD) de `semilla.py` son valores de demostración
  que se cambian en `/parametros`. Deben revisarse con la normativa vigente.
- Las reglas de devoluciones y de productos vencidos deben confirmarse con el propietario.
