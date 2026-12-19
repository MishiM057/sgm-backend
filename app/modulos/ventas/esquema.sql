CREATE TABLE IF NOT EXISTS promocion (
    id_promocion INTEGER PRIMARY KEY AUTOINCREMENT,
    nombre       TEXT NOT NULL,
    tipo         TEXT NOT NULL CHECK (tipo IN ('PORCENTAJE', 'CANTIDAD')),
    porcentaje   DECIMAL(5, 2),
    lleva        INTEGER,
    paga         INTEGER,
    id_producto  INTEGER REFERENCES producto (id_producto),
    id_categoria INTEGER REFERENCES categoria (id_categoria),
    fecha_inicio TEXT NOT NULL,
    fecha_fin    TEXT NOT NULL,
    estado       TEXT NOT NULL CHECK (estado IN ('ACTIVO', 'INACTIVO')),
    CHECK (fecha_inicio <= fecha_fin),
    CHECK ((id_producto IS NULL) <> (id_categoria IS NULL)),
    CHECK ((tipo = 'PORCENTAJE' AND porcentaje > 0 AND porcentaje < 100)
        OR (tipo = 'CANTIDAD' AND lleva > paga AND paga > 0))
);

CREATE TABLE IF NOT EXISTS venta (
    id_venta   INTEGER PRIMARY KEY AUTOINCREMENT,
    id_cliente INTEGER REFERENCES cliente (id_cliente),  -- NULL: Consumidor Final
    id_usuario INTEGER NOT NULL REFERENCES usuario (id_usuario),
    id_caja    INTEGER NOT NULL REFERENCES caja (id_caja),
    fecha_hora TEXT NOT NULL,
    subtotal   DECIMAL(12, 2) NOT NULL,
    descuento  DECIMAL(12, 2) NOT NULL,
    iva        DECIMAL(12, 2) NOT NULL,
    total      DECIMAL(12, 2) NOT NULL CHECK (total > 0),
    vuelto     DECIMAL(12, 2) NOT NULL CHECK (vuelto >= 0),
    estado     TEXT NOT NULL CHECK (estado IN ('CONFIRMADA', 'ANULADA'))
);

CREATE INDEX IF NOT EXISTS ix_venta_fecha ON venta (fecha_hora);
CREATE INDEX IF NOT EXISTS ix_venta_cliente ON venta (id_cliente);

CREATE TABLE IF NOT EXISTS detalle_venta (
    id_detalle_venta INTEGER PRIMARY KEY AUTOINCREMENT,
    id_venta         INTEGER NOT NULL REFERENCES venta (id_venta),
    id_producto      INTEGER NOT NULL REFERENCES producto (id_producto),
    id_promocion     INTEGER REFERENCES promocion (id_promocion),
    cantidad         DECIMAL(12, 3) NOT NULL CHECK (cantidad > 0),
    precio_unitario  DECIMAL(12, 2) NOT NULL,
    descuento        DECIMAL(12, 2) NOT NULL CHECK (descuento >= 0),
    porcentaje_iva   DECIMAL(5, 2) NOT NULL,
    subtotal         DECIMAL(12, 2) NOT NULL,
    iva              DECIMAL(12, 2) NOT NULL,
    total            DECIMAL(12, 2) NOT NULL,
    costo_unitario   DECIMAL(12, 2) NOT NULL  -- costo al momento de la venta, para la utilidad
);

CREATE INDEX IF NOT EXISTS ix_detalle_venta ON detalle_venta (id_venta);

CREATE TABLE IF NOT EXISTS pago (
    id_pago    INTEGER PRIMARY KEY AUTOINCREMENT,
    id_venta   INTEGER NOT NULL REFERENCES venta (id_venta),
    metodo     TEXT NOT NULL CHECK (metodo IN ('EFECTIVO', 'TARJETA', 'TRANSFERENCIA')),
    monto      DECIMAL(12, 2) NOT NULL CHECK (monto > 0),
    referencia TEXT,
    CHECK (metodo = 'EFECTIVO' OR referencia IS NOT NULL)
);

CREATE INDEX IF NOT EXISTS ix_pago_venta ON pago (id_venta);

CREATE TABLE IF NOT EXISTS comprobante (
    id_comprobante    INTEGER PRIMARY KEY AUTOINCREMENT,
    id_venta          INTEGER NOT NULL UNIQUE REFERENCES venta (id_venta),
    numero_secuencial INTEGER NOT NULL UNIQUE,
    fecha_emision     TEXT NOT NULL,
    tipo              TEXT NOT NULL CHECK (tipo IN ('TICKET', 'FACTURA')),
    contenido         TEXT NOT NULL  -- copia en JSON de lo emitido: no cambia si luego se editan datos
);
