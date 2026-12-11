"""Pasos para iniciar sesión en SUNAT SOL con RUC + usuario + clave."""

import time

from selenium.common.exceptions import TimeoutException, WebDriverException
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

# Botones que cierran los avisos, en orden. No incluye "Enviar código(s)"
# para no disparar SMS, ni "Ir al Buzón".
BOTONES_CERRAR = (
    (By.ID, "btnFinalizarValidacionDatos"),  # diálogo "Informativo"
    (By.ID, "btnCerrar"),  # "Continuar sin confirmar" / "Ver más tarde"
    (By.ID, "btnModalInicioCancelar"),  # modales del menú
    (By.XPATH, "//button[contains(normalize-space(), 'Ver más tarde')]"),
    (By.XPATH, "//button[normalize-space()='Cerrar']"),
    (By.XPATH, "//button[contains(normalize-space(), 'Continuar sin confirmar')]"),
    (By.XPATH, "//button[normalize-space()='Finalizar']"),
    (By.XPATH, "//button[contains(normalize-space(), 'Ahora no')]"),
    (By.XPATH, "//button[contains(normalize-space(), 'No, gracias')]"),
)


def _visible(driver: WebDriver, elemento) -> bool:
    return bool(
        driver.execute_script(
            """const e=arguments[0];
            if(!e) return false;
            const s=getComputedStyle(e);
            return s.display!=='none' && s.visibility!=='hidden'
                   && e.getClientRects().length>0;""",
            elemento,
        )
    )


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
        try:
            detalle = driver.find_element(By.TAG_NAME, "body").text.strip()
            detalle = " ".join(detalle.split())[:200]
        except WebDriverException:
            detalle = ""
        raise RuntimeError(
            f"No se pudo iniciar sesión en SUNAT. URL actual: {driver.current_url}. "
            f"Detalle: {detalle}"
        ) from error

    return driver.current_url


def nombre_sesion_sunat(driver: WebDriver) -> str:
    """Devuelve el texto 'Bienvenido, ...' del menú."""
    return driver.find_element(*NOMBRE_USUARIO).text


def seleccionar_sire_sunat(driver: WebDriver, timeout: int = 15) -> str:
    """Abre el menú 'Sistema Integrado de Registros Electrónicos'.

    Deja visible el submenú 'Registros Electrónicos' y devuelve la URL.
    """
    opcion = (
        By.XPATH,
        "//li[contains(@class, 'nivel1')]"
        "[.//span[normalize-space()='Sistema Integrado de Registros Electronicos']]",
    )
    submenu = (
        By.XPATH,
        "//li[contains(@class, 'nivel2')]"
        "[.//span[normalize-space()='Registros Electronicos']]",
    )

    espera = WebDriverWait(driver, timeout)

    # Idempotente: si el submenú ya está abierto, no volver a hacer clic.
    visibles = driver.find_elements(*submenu)
    if not (visibles and _visible(driver, visibles[0])):
        elemento = espera.until(EC.presence_of_element_located(opcion))
        driver.execute_script("arguments[0].click()", elemento)
        espera.until(EC.visibility_of_element_located(submenu))
    return driver.current_url


def abrir_registros_electronicos_sunat(driver: WebDriver, timeout: int = 15) -> str:
    """Entra a 'Registros Electrónicos' y deja visibles sus opciones.

    Opciones que aparecen: Registro de Ventas e Ingresos, Registro de Compras
    y Generación de Registros Electrónicos.
    """
    seleccionar_sire_sunat(driver, timeout)

    submenu = (
        By.XPATH,
        "//li[contains(@class, 'nivel2')]"
        "[.//span[normalize-space()='Registros Electronicos']]",
    )
    primera_opcion = (
        By.XPATH,
        "//li[contains(@class, 'nivel3')]"
        "[.//span[normalize-space()='Registro de Ventas e Ingresos Electronico']]",
    )

    espera = WebDriverWait(driver, timeout)
    visibles = driver.find_elements(*primera_opcion)
    if not (visibles and _visible(driver, visibles[0])):
        opcion = espera.until(EC.visibility_of_element_located(submenu))
        driver.execute_script(
            "arguments[0].scrollIntoView({block:'center'}); arguments[0].click();",
            opcion,
        )
        espera.until(EC.visibility_of_element_located(primera_opcion))
    return driver.current_url


def _cerrar_uno(driver: WebDriver) -> bool:
    """Hace clic en el primer botón de cierre visible del contexto actual."""
    for by, valor in BOTONES_CERRAR:
        for elemento in driver.find_elements(by, valor):
            try:
                if not (elemento.is_displayed() and elemento.is_enabled()):
                    continue
                elemento.click()
                time.sleep(1)
                return True
            except WebDriverException:
                continue
    return False


def cerrar_avisos_sunat(driver: WebDriver, timeout: int = 20) -> int:
    """Cierra todos los avisos que aparecen al entrar. Devuelve cuántos cerró.

    Reentra al iframe en cada vuelta porque el aviso puede recargarse o
    reemplazarse por otro (Informativo, campaña, Buzón, etc.).
    """
    cerrados = 0
    limite = time.time() + timeout

    while time.time() < limite:
        hizo_clic = _cerrar_uno(driver)  # modales del documento principal

        if driver.find_elements(*IFRAME_AVISO):
            try:
                WebDriverWait(driver, 3).until(
                    EC.frame_to_be_available_and_switch_to_it(IFRAME_AVISO)
                )
                hizo_clic = _cerrar_uno(driver) or hizo_clic
            except (TimeoutException, WebDriverException):
                pass
            finally:
                try:
                    driver.switch_to.default_content()
                except WebDriverException:
                    pass

        if hizo_clic:
            cerrados += 1
            # Puede venir otro aviso detrás: damos margen y seguimos.
            limite = time.time() + 5
        else:
            time.sleep(0.5)

    return cerrados
