"""Login en SUNAT SOL usando la primera fila de Data/credenciales.csv.

Columnas esperadas: RUC, usuario, clave.

Uso:
    python main.py                     # headless, cierra al terminar
    python main.py --visible           # muestra el navegador y espera a que lo cierres
    python main.py --visible --esperar 60   # espera 60 segundos y cierra
"""

import argparse
import time
from pathlib import Path

from selenium.common.exceptions import WebDriverException

from Pasos import (
    abrir_navegador,
    abrir_registros_electronicos_sunat,
    cerrar_avisos_sunat,
    cerrar_navegador,
    iniciar_sesion_sunat,
    leer_datos,
    nombre_sesion_sunat,
    seleccionar_sire_sunat,
)

BASE = Path(__file__).resolve().parent
CREDENCIALES = BASE / "Data" / "credenciales.csv"


def esperar_cierre(driver) -> None:
    """Mantiene el proceso vivo hasta que se cierre la ventana."""
    print("Navegador abierto. Ciérralo para terminar.")
    while True:
        try:
            if not driver.window_handles:
                return
        except WebDriverException:
            return
        time.sleep(1)


def main() -> None:
    parser = argparse.ArgumentParser(description="Login automático en SUNAT SOL")
    parser.add_argument("--visible", action="store_true", help="mostrar el navegador")
    parser.add_argument(
        "--sire",
        action="store_true",
        help="abrir el menú Sistema Integrado de Registros Electrónicos",
    )
    parser.add_argument(
        "--registros",
        action="store_true",
        help="entrar a Registros Electrónicos (incluye --sire)",
    )
    parser.add_argument(
        "--esperar",
        type=int,
        default=0,
        help="segundos a esperar tras el login (0 = hasta cerrar la ventana)",
    )
    args = parser.parse_args()

    filas = leer_datos(str(CREDENCIALES))
    ruc, usuario, clave = filas[0][:3]

    driver = abrir_navegador(headless=not args.visible)
    try:
        url = iniciar_sesion_sunat(driver, ruc, usuario, clave)
        print("Login OK:", url)
        print("Sesión:", nombre_sesion_sunat(driver))
        print("Avisos cerrados:", cerrar_avisos_sunat(driver))

        if args.sire or args.registros:
            seleccionar_sire_sunat(driver)
            print("Menú SIRE abierto")

        if args.registros:
            abrir_registros_electronicos_sunat(driver)
            print("Registros Electrónicos abierto")

        if args.visible:
            if args.esperar > 0:
                print(f"Esperando {args.esperar} segundos...")
                time.sleep(args.esperar)
            else:
                esperar_cierre(driver)
        elif args.esperar > 0:
            print(f"Esperando {args.esperar} segundos...")
            time.sleep(args.esperar)
    finally:
        cerrar_navegador(driver)


if __name__ == "__main__":
    main()
