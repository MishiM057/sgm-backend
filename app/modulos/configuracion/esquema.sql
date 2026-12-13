CREATE TABLE IF NOT EXISTS usuario (
    id_usuario      INTEGER PRIMARY KEY AUTOINCREMENT,
    nombres         TEXT NOT NULL,
    cedula          TEXT NOT NULL UNIQUE,
    nombre_usuario  TEXT NOT NULL UNIQUE COLLATE NOCASE,
    contrasena_hash TEXT NOT NULL,
    rol             TEXT NOT NULL CHECK (rol IN ('ADMINISTRADOR', 'CAJERO', 'BODEGUERO')),
    estado          TEXT NOT NULL CHECK (estado IN ('ACTIVO', 'INACTIVO')),
    version_token   INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS auditoria (
    id_auditoria INTEGER PRIMARY KEY AUTOINCREMENT,
    id_usuario   INTEGER NOT NULL REFERENCES usuario (id_usuario),
    operacion    TEXT NOT NULL,
    fecha_hora   TEXT NOT NULL,
    descripcion  TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS categoria (
    id_categoria INTEGER PRIMARY KEY AUTOINCREMENT,
    nombre       TEXT NOT NULL UNIQUE COLLATE NOCASE,
    descripcion  TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS producto (
    id_producto    INTEGER PRIMARY KEY AUTOINCREMENT,
    id_categoria   INTEGER NOT NULL REFERENCES categoria (id_categoria),
    codigo_barras  TEXT NOT NULL UNIQUE COLLATE NOCASE,
    nombre         TEXT NOT NULL,
    unidad_medida  TEXT NOT NULL CHECK (unidad_medida IN ('UNIDAD', 'KILOGRAMO', 'LITRO')),
    costo_unitario DECIMAL(12, 2) NOT NULL CHECK (costo_unitario >= 0),
    precio_venta   DECIMAL(12, 2) NOT NULL CHECK (precio_venta > 0),
    tarifa_iva     TEXT NOT NULL CHECK (tarifa_iva IN ('GENERAL', 'CERO')),
    stock_actual   DECIMAL(12, 3) NOT NULL CHECK (stock_actual >= 0),
    stock_minimo   DECIMAL(12, 3) NOT NULL CHECK (stock_minimo >= 0),
    perecible      BOOLEAN NOT NULL,
    estado         TEXT NOT NULL CHECK (estado IN ('ACTIVO', 'INACTIVO'))
);

CREATE INDEX IF NOT EXISTS ix_producto_categoria ON producto (id_categoria);

-- Una sola fila: los parámetros generales del local
CREATE TABLE IF NOT EXISTS parametro (
    id_parametro               INTEGER PRIMARY KEY CHECK (id_parametro = 1),
    nombre_comercial           TEXT NOT NULL,
    razon_social               TEXT NOT NULL,
    ruc                        TEXT NOT NULL,
    direccion                  TEXT NOT NULL,
    porcentaje_iva             DECIMAL(5, 2) NOT NULL CHECK (porcentaje_iva BETWEEN 0 AND 100),
    moneda                     TEXT NOT NULL CHECK (moneda = 'USD'),
    monto_max_consumidor_final DECIMAL(12, 2) NOT NULL CHECK (monto_max_consumidor_final > 0),
    secuencial_inicial         INTEGER NOT NULL CHECK (secuencial_inicial > 0)
);
