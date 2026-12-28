"""Cuenta métodos y funciones alcanzados a partir del JSON generado por Coverage.py."""
import argparse
import ast
import json
from pathlib import Path


def porcentaje(cubiertos, total):
    return 100 * cubiertos / total if total else 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reporte", nargs="?", default="coverage.json")
    parser.add_argument("--archivos", nargs="+", help="Rutas concretas para limitar el alcance")
    args = parser.parse_args()
    archivos = json.loads(Path(args.reporte).read_text(encoding="utf-8"))["files"]
    if args.archivos:
        seleccion = {Path(p).as_posix() for p in args.archivos}
        archivos = {p: v for p, v in archivos.items() if Path(p).as_posix() in seleccion}
        if len(archivos) != len(seleccion):
            parser.error("Alguna ruta solicitada no está en el reporte.")

    total_metodos = cubiertos_metodos = 0
    total_funciones = cubiertos_funciones = 0
    for ruta, datos in archivos.items():
        if "functions" not in datos:
            parser.error("El JSON no contiene datos por función. Actualice coverage.py.")
        funciones = datos["functions"]
        for nombre, info in funciones.items():
            resumen = info["summary"]
            if nombre and resumen["num_statements"]:
                total_funciones += 1
                cubiertos_funciones += resumen["covered_lines"] > 0

        # Métodos de clases de nivel de módulo, incluidos constructores y propiedades.
        arbol = ast.parse(Path(ruta).read_text(encoding="utf-8"))
        for clase in (n for n in arbol.body if isinstance(n, ast.ClassDef)):
            for metodo in (n for n in clase.body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))):
                info = funciones.get(f"{clase.name}.{metodo.name}")
                if info and info["summary"]["num_statements"]:
                    total_metodos += 1
                    cubiertos_metodos += info["summary"]["covered_lines"] > 0

    print(f"Métodos alcanzados: {cubiertos_metodos}/{total_metodos} "
          f"({porcentaje(cubiertos_metodos, total_metodos):.2f}%)")
    print(f"Funciones y métodos alcanzados: {cubiertos_funciones}/{total_funciones} "
          f"({porcentaje(cubiertos_funciones, total_funciones):.2f}%)")
    print("Criterio: al menos una línea ejecutable del cuerpo fue ejecutada.")
    print("Alcance: métodos declarados en clases de nivel de módulo; el conteo de funciones incluye métodos.")
    print("Este indicador no equivale a cobertura de líneas, ramas ni calidad de aserciones.")
    if not total_metodos:
        raise SystemExit("No hay métodos con líneas ejecutables en el alcance.")


if __name__ == "__main__":
    main()
