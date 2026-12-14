CREATE TABLE IF NOT EXISTS proveedor (
    id_proveedor       INTEGER PRIMARY KEY AUTOINCREMENT,
    ruc                TEXT NOT NULL UNIQUE,
    razon_social       TEXT NOT NULL,
    nombre_comercial   TEXT NOT NULL,
    telefono           TEXT NOT NULL,
    correo             TEXT NOT NULL,
    direccion          TEXT NOT NULL,
    plazo_credito_dias INTEGER NOT NULL CHECK (plazo_credito_dias >= 0)
);

CREATE TABLE IF NOT EXISTS orden_compra (
    id_orden     INTEGER PRIMARY KEY AUTOINCREMENT,
    id_proveedor INTEGER NOT NULL REFERENCES proveedor (id_proveedor),
    id_usuario   INTEGER NOT NULL REFERENCES usuario (id_usuario),
    fecha        TEXT NOT NULL,
    estado       TEXT NOT NULL
                 CHECK (estado IN ('PENDIENTE', 'RECIBIDO_PARCIAL', 'RECIBIDO_TOTAL', 'ANULADO')),
    total        DECIMAL(12, 2) NOT NULL
);

CREATE INDEX IF NOT EXISTS ix_orden_proveedor ON orden_compra (id_proveedor);

CREATE TABLE IF NOT EXISTS detalle_orden_compra (
    id_detalle_orden    INTEGER PRIMARY KEY AUTOINCREMENT,
    id_orden            INTEGER NOT NULL REFERENCES orden_compra (id_orden),
    id_producto         INTEGER NOT NULL REFERENCES producto (id_producto),
    cantidad_solicitada DECIMAL(12, 3) NOT NULL CHECK (cantidad_solicitada > 0),
    cantidad_recibida   DECIMAL(12, 3) NOT NULL,
    costo_unitario      DECIMAL(12, 2) NOT NULL CHECK (costo_unitario >= 0),
    UNIQUE (id_orden, id_producto),
    CHECK (cantidad_recibida BETWEEN 0 AND cantidad_solicitada)
);
