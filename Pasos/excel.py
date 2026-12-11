"""Exportar las Propuestas del RVIE (Ventas) y del RCE (Compras) a Excel."""

import re
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter


def _numero(valor: str):
    """Convierte montos tipo '3,150.00' a número; deja el resto como texto."""
    if isinstance(valor, str) and re.fullmatch(r"-?\d{1,3}(,\d{3})*\.\d{2}", valor):
        return float(valor.replace(",", ""))
    return valor


def _escribir_hoja(ws, datos: dict, titulo: str, fuente: str) -> None:
    """Escribe en ``ws`` título, encabezados, registros y totales.

    ``datos`` debe traer: periodo, grupos, headers, filas y totales.
    ``totales`` puede venir más corto que ``headers`` (p. ej. el tfoot
    del RCE); las columnas que faltan se rellenan con vacíos.
    """
    headers = list(datos["headers"])
    filas = list(datos["filas"])
    totales = list(datos.get("totales") or [])
    grupos = datos.get("grupos") or []

    if headers:
        headers[0] = headers[0] or "Sel."
    if len(totales) < len(headers):
        totales = totales + [""] * (len(headers) - len(totales))
    escribir_totales = any(str(v).strip() for v in totales)

    azul = PatternFill("solid", fgColor="1F4E78")
    gris = PatternFill("solid", fgColor="D9E1F2")
    amarillo = PatternFill("solid", fgColor="FFF2CC")
    blanco_bold = Font(bold=True, color="FFFFFF")
    borde = Border(
        top=Side(style="thin", color="999999"),
        bottom=Side(style="thin", color="999999"),
    )

    ws["A1"] = titulo
    ws["A1"].font = Font(bold=True, size=14)
    ws["A2"] = f"Período: {datos.get('periodo', '')}"
    ws["A3"] = f"Registros: {len(filas)}"
    ws["A4"] = fuente

    # Fila de grupos, replicando los encabezados agrupados de la web.
    fila_grupos = 6
    columna = 1
    for texto, span in grupos:
        if texto:
            celda = ws.cell(row=fila_grupos, column=columna, value=texto)
            celda.fill = gris
            celda.font = Font(bold=True)
            celda.alignment = Alignment(horizontal="center", vertical="center")
            if span > 1:
                ws.merge_cells(
                    start_row=fila_grupos,
                    start_column=columna,
                    end_row=fila_grupos,
                    end_column=columna + span - 1,
                )
        columna += span

    # Encabezados de columna.
    fila_headers = 7
    for c, header in enumerate(headers, 1):
        celda = ws.cell(row=fila_headers, column=c, value=header)
        celda.fill = azul
        celda.font = blanco_bold
        celda.alignment = Alignment(
            horizontal="center", vertical="center", wrap_text=True
        )
        celda.border = borde
    ws.row_dimensions[fila_headers].height = 45

    # Registros (la primera celda es la marca de selección).
    primera = fila_headers + 1
    for i, valores in enumerate(filas):
        ws.cell(row=primera + i, column=1, value="Sí")
        for c, valor in enumerate(valores[1:], 2):
            ws.cell(row=primera + i, column=c, value=_numero(valor))

    # Totales.
    fila_total = primera + len(filas)
    if escribir_totales:
        for c, valor in enumerate(totales, 1):
            celda = ws.cell(
                row=fila_total,
                column=c,
                value=valor if c == 1 else _numero(valor),
            )
            celda.font = Font(bold=True)
            celda.fill = amarillo
            celda.border = Border(top=Side(style="double", color="000000"))

    # Anchos de columna.
    ultima = fila_total if escribir_totales else primera + len(filas) - 1
    for c in range(1, len(headers) + 1):
        largo = max(
            [len(str(headers[c - 1]))]
            + [
                len(str(ws.cell(row=r, column=c).value or ""))
                for r in range(primera, ultima + 1)
            ]
        )
        ws.column_dimensions[get_column_letter(c)].width = min(max(10, largo + 2), 32)

    ws.freeze_panes = f"A{primera}"
    ws.auto_filter.ref = (
        f"A{fila_headers}:{get_column_letter(len(headers))}"
        f"{primera + len(filas) - 1}"
    )


def guardar_propuesta_excel(datos: dict, ruta: str | Path) -> Path:
    """Escribe la Propuesta del RVIE (Ventas) en un .xlsx de una hoja."""
    destino = Path(ruta)
    destino.parent.mkdir(parents=True, exist_ok=True)

    wb = Workbook()
    ws = wb.active
    ws.title = "Propuesta RVIE"
    _escribir_hoja(
        ws,
        datos,
        "Propuesta del RVIE - Incluidos",
        "Fuente: SUNAT SOL - SIRE - Registro de Ventas e Ingresos Electrónicos",
    )

    wb.save(destino)
    return destino


def agregar_hoja_propuesta(wb, datos: dict, nombre_hoja: str,
                           titulo: str, fuente: str):
    """Agrega una hoja con una propuesta al libro ``wb`` y la devuelve."""
    ws = wb.create_sheet(nombre_hoja)
    _escribir_hoja(ws, datos, titulo, fuente)
    return ws


def guardar_excel_combinado(datos_ventas: dict | None,
                            datos_compras: dict | None,
                            ruta: str | Path) -> Path:
    """Guarda Ventas y/o Compras en un solo .xlsx (hojas 'Ventas'/'Compras')."""
    if datos_ventas is None and datos_compras is None:
        raise ValueError("Debe indicarse al menos una propuesta (Ventas o Compras).")

    destino = Path(ruta)
    destino.parent.mkdir(parents=True, exist_ok=True)

    wb = Workbook()
    if datos_ventas is not None:
        ws = wb.active
        ws.title = "Ventas"
        _escribir_hoja(
            ws,
            datos_ventas,
            "Propuesta del RVIE - Incluidos",
            "Fuente: SUNAT SOL - SIRE - Registro de Ventas e Ingresos Electrónicos",
        )
    if datos_compras is not None:
        if datos_ventas is None:
            ws = wb.active
            ws.title = "Compras"
        else:
            ws = wb.create_sheet("Compras")
        _escribir_hoja(
            ws,
            datos_compras,
            "Propuesta del RCE - Compras",
            "Fuente: SUNAT SOL - SIRE - Registro de Compras Electrónico - Propuesta del RCE",
        )

    wb.save(destino)
    return destino
