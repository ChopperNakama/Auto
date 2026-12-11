"""Pasos reutilizables de automatización del navegador."""

from .acciones import (
    captura,
    escribir,
    esperar_texto,
    hacer_clic,
    ir_a,
    por_css,
    por_id,
    por_xpath,
)
from .datos import leer_datos
from .excel import guardar_excel_combinado, guardar_propuesta_excel
from .login import Selectores, iniciar_sesion
from .navegador import abrir_navegador, cerrar_navegador, esperar
from .rce import abrir_gestion_compras_sunat, extraer_propuesta_rce_sunat
from .rvie import (
    abrir_gestion_ventas_sunat,
    abrir_pestana_sunat,
    extraer_propuesta_rvie_sunat,
)
from .sunat import (
    abrir_registros_electronicos_sunat,
    cerrar_avisos_sunat,
    iniciar_sesion_sunat,
    nombre_sesion_sunat,
    seleccionar_sire_sunat,
)

__all__ = [
    "leer_datos",
    "abrir_navegador",
    "cerrar_navegador",
    "esperar",
    "iniciar_sesion",
    "Selectores",
    "ir_a",
    "escribir",
    "hacer_clic",
    "esperar_texto",
    "captura",
    "por_id",
    "por_css",
    "por_xpath",
    "iniciar_sesion_sunat",
    "nombre_sesion_sunat",
    "cerrar_avisos_sunat",
    "seleccionar_sire_sunat",
    "abrir_registros_electronicos_sunat",
    "abrir_gestion_ventas_sunat",
    "abrir_pestana_sunat",
    "extraer_propuesta_rvie_sunat",
    "abrir_gestion_compras_sunat",
    "extraer_propuesta_rce_sunat",
    "guardar_propuesta_excel",
    "guardar_excel_combinado",
]
