-- Cada fila de caja representa un turno
CREATE TABLE IF NOT EXISTS caja (
    id_caja        INTEGER PRIMARY KEY AUTOINCREMENT,
    id_usuario     INTEGER NOT NULL REFERENCES usuario (id_usuario),
    fecha_apertura TEXT NOT NULL,
    monto_inicial  DECIMAL(12, 2) NOT NULL CHECK (monto_inicial >= 0),
    estado         TEXT NOT NULL CHECK (estado IN ('ABIERTA', 'EN_ARQUEO', 'CERRADA'))
);

-- Un cajero no puede tener dos turnos activos a la vez
CREATE UNIQUE INDEX IF NOT EXISTS ux_caja_activa ON caja (id_usuario) WHERE estado <> 'CERRADA';

CREATE TABLE IF NOT EXISTS movimiento_caja (
    id_movimiento INTEGER PRIMARY KEY AUTOINCREMENT,
    id_caja       INTEGER NOT NULL REFERENCES caja (id_caja),
    id_usuario    INTEGER NOT NULL REFERENCES usuario (id_usuario),
    fecha         TEXT NOT NULL,
    tipo          TEXT NOT NULL CHECK (tipo IN ('VENTA', 'ANULACION', 'INGRESO', 'RETIRO')),
    medio         TEXT NOT NULL CHECK (medio IN ('EFECTIVO', 'TARJETA', 'TRANSFERENCIA')),
    monto         DECIMAL(12, 2) NOT NULL CHECK (monto > 0),
    justificacion TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS ix_movimiento_caja ON movimiento_caja (id_caja);

CREATE TABLE IF NOT EXISTS cierre_caja (
    id_cierre              INTEGER PRIMARY KEY AUTOINCREMENT,
    id_caja                INTEGER NOT NULL UNIQUE REFERENCES caja (id_caja),
    id_usuario             INTEGER NOT NULL REFERENCES usuario (id_usuario),
    fecha_cierre           TEXT NOT NULL,
    conteo_efectivo        TEXT NOT NULL,  -- JSON con el conteo por denominación
    efectivo_contado       DECIMAL(12, 2) NOT NULL,
    tarjeta_contado        DECIMAL(12, 2) NOT NULL,
    transferencia_contado  DECIMAL(12, 2) NOT NULL,
    efectivo_esperado      DECIMAL(12, 2) NOT NULL,
    tarjeta_esperado       DECIMAL(12, 2) NOT NULL,
    transferencia_esperado DECIMAL(12, 2) NOT NULL,
    total_contado          DECIMAL(12, 2) NOT NULL,
    diferencia             DECIMAL(12, 2) NOT NULL,
    resultado              TEXT NOT NULL CHECK (resultado IN ('SOBRANTE', 'FALTANTE', 'CUADRADO'))
);
