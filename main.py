"""Login en SUNAT SOL usando la primera fila de Data/credenciales.csv.

Columnas esperadas: RUC, usuario, clave.
"""

from pathlib import Path

from Inicio import leer_datos
from Pasos import (
    abrir_navegador,
    cerrar_aviso_sunat,
    cerrar_navegador,
    iniciar_sesion_sunat,
    nombre_sesion_sunat,
)

BASE = Path(__file__).resolve().parent
CREDENCIALES = BASE / "Data" / "credenciales.csv"


def main() -> None:
    filas = leer_datos(str(CREDENCIALES))
    ruc, usuario, clave = filas[0][:3]

    driver = abrir_navegador(headless=True)
    try:
        url = iniciar_sesion_sunat(driver, ruc, usuario, clave)
        print("Login OK:", url)
        print("Sesión:", nombre_sesion_sunat(driver))
        print("Aviso cerrado:", cerrar_aviso_sunat(driver))
    finally:
        cerrar_navegador(driver)


if __name__ == "__main__":
    main()
