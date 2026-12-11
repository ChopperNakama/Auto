"""Login en SUNAT SOL usando una fila de Data/credenciales.csv.

Columnas esperadas: RUC, usuario, clave.

Uso:
    python main.py                     # headless, cierra al terminar
    python main.py --visible           # muestra el navegador y espera a que lo cierres
    python main.py --visible --esperar 60   # espera 60 segundos y cierra
    python main.py --visible --propuesta --fila 7 --anio 2026 --mes NOV
    python main.py --visible --propuesta --compras --fila 7 --anio 2026 --mes NOV
"""

import argparse
import re
import time
from pathlib import Path

from selenium.common.exceptions import WebDriverException

from Pasos import (
    abrir_gestion_compras_sunat,
    abrir_gestion_ventas_sunat,
    abrir_navegador,
    abrir_registros_electronicos_sunat,
    cerrar_avisos_sunat,
    cerrar_navegador,
    extraer_propuesta_rce_sunat,
    extraer_propuesta_rvie_sunat,
    guardar_excel_combinado,
    guardar_propuesta_excel,
    iniciar_sesion_sunat,
    leer_datos,
    nombre_sesion_sunat,
    seleccionar_sire_sunat,
)

BASE = Path(__file__).resolve().parent
CREDENCIALES = BASE / "Data" / "credenciales.csv"
SALIDAS = BASE / "Salidas"


def _destino_excel(args, sesion: str, hay_ventas: bool, hay_compras: bool) -> Path:
    """Ruta de salida por defecto según lo extraído.

    Ventas + Compras: ``Salidas/<NOMBRE_DEL_TITULAR>_Propuesta_<año>-<mes>.xlsx``.
    Solo Ventas: ``Propuesta_RVIE_<año>-<mes>.xlsx``; solo Compras:
    ``Propuesta_RCE_<año>-<mes>.xlsx``. ``--excel`` siempre manda.
    """
    if args.excel:
        return Path(args.excel)
    if hay_ventas and hay_compras:
        nombre = sesion.split(",", 1)[-1]
        nombre = re.sub(r"[^A-Za-z0-9]+", "_", nombre).strip("_").upper()
        if nombre:
            return SALIDAS / f"{nombre}_Propuesta_{args.anio}-{args.mes}.xlsx"
        return SALIDAS / f"Propuesta_RVIE_RCE_{args.anio}-{args.mes}.xlsx"
    if hay_compras:
        return SALIDAS / f"Propuesta_RCE_{args.anio}-{args.mes}.xlsx"
    return SALIDAS / f"Propuesta_RVIE_{args.anio}-{args.mes}.xlsx"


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
        "--compras",
        action="store_true",
        help="extraer la Propuesta del RCE a Excel (incluye --registros); "
        "con --propuesta genera un Excel combinado (hojas Ventas y Compras)",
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
        help="ruta del Excel de salida (por defecto según --propuesta/--compras; "
        "combinado: Salidas/<TITULAR>_Propuesta_<año>-<mes>.xlsx)",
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
        sesion = nombre_sesion_sunat(driver)
        print("Sesión:", sesion)
        print("Avisos cerrados:", cerrar_avisos_sunat(driver))

        if args.registros or args.propuesta or args.compras:
            abrir_registros_electronicos_sunat(driver)
            print("Registros Electrónicos abierto")
        elif args.sire:
            seleccionar_sire_sunat(driver)
            print("Menú SIRE abierto")

        datos_ventas = None
        datos_compras = None

        if args.propuesta:
            abrir_gestion_ventas_sunat(driver)
            print("Gestión de Ventas e Ingresos abierto")
            datos_ventas = extraer_propuesta_rvie_sunat(driver, args.anio, args.mes)

        if args.compras:
            abrir_gestion_compras_sunat(driver)
            print("Gestión de Compras abierto")
            datos_compras = extraer_propuesta_rce_sunat(driver, args.anio, args.mes)

        if datos_ventas is not None or datos_compras is not None:
            destino = _destino_excel(
                args,
                sesion,
                datos_ventas is not None,
                datos_compras is not None,
            )
            if datos_ventas is not None and datos_compras is not None:
                ruta = guardar_excel_combinado(datos_ventas, datos_compras, destino)
            elif datos_ventas is not None:
                ruta = guardar_propuesta_excel(datos_ventas, destino)
            else:
                ruta = guardar_excel_combinado(None, datos_compras, destino)
            total_registros = sum(
                len(d["filas"])
                for d in (datos_ventas, datos_compras)
                if d is not None
            )
            print(f"Excel guardado: {ruta} ({total_registros} registros)")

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
