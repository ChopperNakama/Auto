"""Pasos básicos para armar cualquier flujo."""

from pathlib import Path

from selenium.webdriver.common.by import By
from selenium.webdriver.remote.webdriver import WebDriver
from selenium.webdriver.support import expected_conditions as EC

from .navegador import esperar

Selector = tuple[str, str]


def ir_a(driver: WebDriver, url: str) -> None:
    """Navega a una URL."""
    driver.get(url)


def escribir(driver: WebDriver, selector: Selector, texto: str, timeout: int = 15) -> None:
    """Espera un campo visible, lo limpia y escribe el texto."""
    campo = esperar(driver, timeout).until(EC.visibility_of_element_located(selector))
    campo.clear()
    campo.send_keys(texto)


def hacer_clic(driver: WebDriver, selector: Selector, timeout: int = 15) -> None:
    """Espera un elemento clicable y hace clic."""
    elemento = esperar(driver, timeout).until(EC.element_to_be_clickable(selector))
    elemento.click()


def esperar_texto(driver: WebDriver, selector: Selector, texto: str, timeout: int = 15) -> None:
    """Espera a que un elemento contenga cierto texto."""
    esperar(driver, timeout).until(EC.text_to_be_present_in_element(selector, texto))


def captura(driver: WebDriver, ruta: str = "captura.png") -> Path:
    """Guarda una captura de pantalla y devuelve la ruta."""
    destino = Path(ruta)
    destino.parent.mkdir(parents=True, exist_ok=True)
    driver.save_screenshot(str(destino))
    return destino


def por_id(valor: str) -> Selector:
    return (By.ID, valor)


def por_css(valor: str) -> Selector:
    return (By.CSS_SELECTOR, valor)


def por_xpath(valor: str) -> Selector:
    return (By.XPATH, valor)
