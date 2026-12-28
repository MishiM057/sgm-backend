CREATE TABLE IF NOT EXISTS cliente (
    id_cliente          INTEGER PRIMARY KEY AUTOINCREMENT,
    tipo_identificacion TEXT NOT NULL CHECK (tipo_identificacion IN ('CEDULA', 'RUC', 'PASAPORTE')),
    identificacion      TEXT NOT NULL UNIQUE COLLATE NOCASE,
    nombre              TEXT NOT NULL,
    direccion           TEXT NOT NULL,
    telefono            TEXT NOT NULL,
    correo              TEXT NOT NULL
);
