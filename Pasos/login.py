"""Paso 2: iniciar sesión en un sitio genérico."""

from dataclasses import dataclass

from selenium.webdriver.remote.webdriver import WebDriver
from selenium.webdriver.support import expected_conditions as EC

from .acciones import Selector, escribir, hacer_clic, ir_a
from .navegador import esperar


@dataclass(frozen=True)
class Selectores:
    """Selectores (By, valor) del formulario de login."""

    usuario: Selector
    clave: Selector
    boton: Selector
    # Opcional: algo que aparezca solo cuando el login funcionó.
    exito: Selector | None = None


def iniciar_sesion(
    driver: WebDriver,
    url: str,
    usuario: str,
    clave: str,
    selectores: Selectores,
    timeout: int = 15,
) -> str:
    """Completa el login y devuelve la URL en la que quedó el navegador."""
    ir_a(driver, url)
    escribir(driver, selectores.usuario, usuario, timeout)
    escribir(driver, selectores.clave, clave, timeout)
    hacer_clic(driver, selectores.boton, timeout)

    if selectores.exito is not None:
        esperar(driver, timeout).until(
            EC.presence_of_element_located(selectores.exito)
        )
    return driver.current_url
