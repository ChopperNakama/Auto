"""Paso 1: abrir y cerrar el navegador."""

from selenium import webdriver
from selenium.webdriver.edge.options import Options
from selenium.webdriver.remote.webdriver import WebDriver
from selenium.webdriver.support.ui import WebDriverWait

# Headless de Edge se identifica como "HeadlessEdg" y SUNAT resetea la conexión.
# Con un user-agent normal el sitio responde bien.
USER_AGENT = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/157.0.0.0 Safari/537.36 Edg/157.0.0.0"
)


def abrir_navegador(headless: bool = False, timeout: int = 15) -> WebDriver:
    """Abre Edge y devuelve el driver listo para usar."""
    opciones = Options()
    opciones.add_argument("--start-maximized")
    opciones.add_argument("--disable-notifications")
    if headless:
        opciones.add_argument("--headless=new")
        opciones.add_argument(f"--user-agent={USER_AGENT}")
        opciones.add_argument("--window-size=1280,900")
        opciones.add_argument("--disable-blink-features=AutomationControlled")
        opciones.add_argument("--lang=es-PE")

    driver = webdriver.Edge(options=opciones)
    driver.set_page_load_timeout(timeout * 2)
    return driver


def esperar(driver: WebDriver, timeout: int = 15) -> WebDriverWait:
    """Espera explícita para usar con until(...)."""
    return WebDriverWait(driver, timeout)


def cerrar_navegador(driver: WebDriver | None) -> None:
    """Cierra el navegador sin fallar si ya estaba cerrado."""
    if driver is not None:
        try:
            driver.quit()
        except Exception:
            pass
