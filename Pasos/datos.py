"""Paso 0: leer datos desde archivos CSV."""

import csv


def leer_datos(ruta: str) -> list[list[str]]:
    """Lee un CSV y devuelve una lista con todas sus filas."""
    with open(ruta, newline="", encoding="utf-8") as archivo:
        return list(csv.reader(archivo))
