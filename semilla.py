"""Carga datos de demostración: python semilla.py

Cada módulo puede tener un archivo semilla.py con una función sembrar().
Se ejecutan en el orden de MODULOS y en una sola transacción.
"""
from importlib import import_module

from app import create_app, modulos_disponibles
from app.database import obtener_conexion, transaccion


def main():
    app = create_app()
    with app.app_context():
        if obtener_conexion().execute("SELECT 1 FROM usuario LIMIT 1").fetchone():
            print("La base ya tiene datos. Borra la carpeta 'instance' si quieres empezar de cero.")
            return
        with transaccion():
            for nombre in modulos_disponibles():
                try:
                    modulo = import_module(f"app.modulos.{nombre}.semilla")
                except ModuleNotFoundError as error:
                    if error.name != f"app.modulos.{nombre}.semilla":
                        raise
                    continue
                modulo.sembrar()
                print(f"Datos de demostración cargados: {nombre}")


if __name__ == "__main__":
    main()
