"""Login en SUNAT SOL usando una fila de Data/credenciales.csv.

Columnas esperadas: RUC, usuario, clave.

Uso:
    python main.py                     # headless, cierra al terminar
    python main.py --visible           # muestra el navegador y espera a que lo cierres
    python main.py --visible --esperar 60   # espera 60 segundos y cierra
    python main.py --visible --propuesta --fila 7 --anio 2026 --mes NOV
"""

import argparse
import time
from pathlib import Path

from selenium.common.exceptions import WebDriverException

from Pasos import (
    abrir_gestion_ventas_sunat,
    abrir_navegador,
    abrir_registros_electronicos_sunat,
    cerrar_avisos_sunat,
    cerrar_navegador,
    extraer_propuesta_rvie_sunat,
    guardar_propuesta_excel,
    iniciar_sesion_sunat,
    leer_datos,
    nombre_sesion_sunat,
    seleccionar_sire_sunat,
)

BASE = Path(__file__).resolve().parent
CREDENCIALES = BASE / "Data" / "credenciales.csv"
SALIDAS = BASE / "Salidas"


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
        "--propuesta",
        action="store_true",
        help="extraer la Propuesta del RVIE a Excel (incluye --registros)",
    )
    parser.add_argument(
        "--anio",
        default="2026",
        help="año del período a consultar (por defecto 2026)",
    )
    parser.add_argument(
        "--mes",
        default="NOV",
        help="mes del período a consultar (por defecto NOV)",
    )
    parser.add_argument(
        "--excel",
        default=None,
        help="ruta del Excel de salida (por defecto Salidas/Propuesta_RVIE_<año>-<mes>.xlsx)",
    )
    parser.add_argument(
        "--esperar",
        type=int,
        default=0,
        help="segundos a esperar tras el login (0 = hasta cerrar la ventana)",
    )
    parser.add_argument(
        "--fila",
        type=int,
        default=1,
        help="fila del CSV a usar, empezando en 1 (por defecto 1)",
    )
    args = parser.parse_args()

    filas = leer_datos(str(CREDENCIALES))
    if not 1 <= args.fila <= len(filas):
        raise SystemExit(
            f"La fila {args.fila} no existe; el CSV tiene {len(filas)} filas."
        )
    fila = filas[args.fila - 1]
    if len(fila) < 3:
        raise SystemExit(
            f"La fila {args.fila} no tiene las 3 columnas esperadas (RUC, usuario, clave)."
        )
    ruc, usuario, clave = fila[:3]

    driver = abrir_navegador(headless=not args.visible)
    try:
        url = iniciar_sesion_sunat(driver, ruc, usuario, clave)
        print("Login OK:", url)
        print("Sesión:", nombre_sesion_sunat(driver))
        print("Avisos cerrados:", cerrar_avisos_sunat(driver))

        if args.registros or args.propuesta:
            abrir_registros_electronicos_sunat(driver)
            print("Registros Electrónicos abierto")
        elif args.sire:
            seleccionar_sire_sunat(driver)
            print("Menú SIRE abierto")

        if args.propuesta:
            abrir_gestion_ventas_sunat(driver)
            print("Gestión de Ventas e Ingresos abierto")

            datos = extraer_propuesta_rvie_sunat(driver, args.anio, args.mes)
            destino = (
                Path(args.excel)
                if args.excel
                else SALIDAS / f"Propuesta_RVIE_{args.anio}-{args.mes}.xlsx"
            )
            ruta = guardar_propuesta_excel(datos, destino)
            print(f"Excel guardado: {ruta} ({len(datos['filas'])} registros)")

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
