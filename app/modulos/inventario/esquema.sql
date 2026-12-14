CREATE TABLE IF NOT EXISTS recepcion (
    id_recepcion      INTEGER PRIMARY KEY AUTOINCREMENT,
    id_orden          INTEGER REFERENCES orden_compra (id_orden),
    id_proveedor      INTEGER NOT NULL REFERENCES proveedor (id_proveedor),
    numero_factura    TEXT,
    id_usuario        INTEGER NOT NULL REFERENCES usuario (id_usuario),
    fecha             TEXT NOT NULL,
    cantidad_recibida DECIMAL(12, 3) NOT NULL CHECK (cantidad_recibida > 0),
    CHECK (id_orden IS NOT NULL OR numero_factura IS NOT NULL)
);

CREATE TABLE IF NOT EXISTS lote (
    id_lote             INTEGER PRIMARY KEY AUTOINCREMENT,
    id_producto         INTEGER NOT NULL REFERENCES producto (id_producto),
    id_recepcion        INTEGER NOT NULL REFERENCES recepcion (id_recepcion),
    fecha_recepcion     TEXT NOT NULL,
    fecha_caducidad     TEXT,
    cantidad            DECIMAL(12, 3) NOT NULL CHECK (cantidad > 0),
    cantidad_disponible DECIMAL(12, 3) NOT NULL,
    costo_unitario      DECIMAL(12, 2) NOT NULL CHECK (costo_unitario >= 0),
    ubicacion           TEXT NOT NULL,
    CHECK (cantidad_disponible BETWEEN 0 AND cantidad)
);

CREATE INDEX IF NOT EXISTS ix_lote_producto ON lote (id_producto);

CREATE TABLE IF NOT EXISTS movimiento_inventario (
    id_movimiento INTEGER PRIMARY KEY AUTOINCREMENT,
    id_producto   INTEGER NOT NULL REFERENCES producto (id_producto),
    id_usuario    INTEGER NOT NULL REFERENCES usuario (id_usuario),
    id_lote       INTEGER NOT NULL REFERENCES lote (id_lote),
    tipo          TEXT NOT NULL
                  CHECK (tipo IN ('RECEPCION', 'VENTA', 'MERMA', 'DANO', 'ANULACION_VENTA')),
    cantidad      DECIMAL(12, 3) NOT NULL,  -- positiva si ingresa, negativa si sale
    fecha         TEXT NOT NULL,
    motivo        TEXT NOT NULL,
    id_venta      INTEGER                   -- venta que originó el movimiento
);

CREATE INDEX IF NOT EXISTS ix_movimiento_producto ON movimiento_inventario (id_producto);
CREATE INDEX IF NOT EXISTS ix_movimiento_venta ON movimiento_inventario (id_venta);
