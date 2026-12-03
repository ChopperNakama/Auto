"""Pasos para iniciar sesión en SUNAT SOL con RUC + usuario + clave."""

from selenium.common.exceptions import TimeoutException
from selenium.webdriver.common.by import By
from selenium.webdriver.remote.webdriver import WebDriver
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

# Entrada pública del menú: redirige sola al login con un state nuevo.
URL_MENU = "https://e-menu.sunat.gob.pe/cl-ti-itmenu/MenuInternet.htm"

# Selectores del formulario de login (modo RUC).
CAMPO_RUC = (By.ID, "txtRuc")
CAMPO_USUARIO = (By.ID, "txtUsuario")
CAMPO_CLAVE = (By.ID, "txtContrasena")
BOTON_INGRESAR = (By.ID, "btnAceptar")

# Elementos que confirman que el login terminó bien.
BOTON_SALIR = (By.ID, "btnSalir")
NOMBRE_USUARIO = (By.ID, "aOpcionUsuario2")

# Aviso de validación de correo/celular que aparece incrustado al entrar.
IFRAME_AVISO = (By.ID, "ifrVCE")


def iniciar_sesion_sunat(
    driver: WebDriver,
    ruc: str,
    usuario: str,
    clave: str,
    timeout: int = 30,
) -> str:
    """Abre el menú SOL, completa el login y devuelve la URL del menú."""
    driver.get(URL_MENU)
    espera = WebDriverWait(driver, timeout)

    espera.until(EC.visibility_of_element_located(CAMPO_RUC))
    driver.find_element(*CAMPO_RUC).send_keys(ruc)
    driver.find_element(*CAMPO_USUARIO).send_keys(usuario)
    driver.find_element(*CAMPO_CLAVE).send_keys(clave)
    driver.find_element(*BOTON_INGRESAR).click()

    try:
        espera.until(EC.url_contains("MenuInternet.htm"))
        espera.until(EC.presence_of_element_located(BOTON_SALIR))
    except TimeoutException as error:
        raise RuntimeError(
            f"No se pudo iniciar sesión en SUNAT. URL actual: {driver.current_url}"
        ) from error

    return driver.current_url


def nombre_sesion_sunat(driver: WebDriver) -> str:
    """Devuelve el texto 'Bienvenido, ...' del menú."""
    return driver.find_element(*NOMBRE_USUARIO).text


def cerrar_aviso_sunat(driver: WebDriver, timeout: int = 10) -> bool:
    """Cierra el aviso de correo/celular si aparece. Devuelve True si cerró algo."""
    try:
        WebDriverWait(driver, timeout).until(
            EC.frame_to_be_available_and_switch_to_it(IFRAME_AVISO)
        )
    except TimeoutException:
        return False

    try:
        for xpath in (
            "//button[normalize-space()='Finalizar']",
            "//button[contains(normalize-space(), 'Continuar sin confirmar')]",
        ):
            try:
                boton = WebDriverWait(driver, 5).until(
                    EC.element_to_be_clickable((By.XPATH, xpath))
                )
                boton.click()
                return True
            except TimeoutException:
                continue
        return False
    finally:
        driver.switch_to.default_content()
