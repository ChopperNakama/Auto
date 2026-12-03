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
from .login import Selectores, iniciar_sesion
from .navegador import abrir_navegador, cerrar_navegador, esperar
from .sunat import (
    cerrar_aviso_sunat,
    iniciar_sesion_sunat,
    nombre_sesion_sunat,
)

__all__ = [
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
    "cerrar_aviso_sunat",
]
