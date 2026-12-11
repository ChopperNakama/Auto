"""Pasos del módulo SIRE: Registro de Ventas e Ingresos -> Propuesta del RVIE."""

import re
import time

from selenium.common.exceptions import TimeoutException
from selenium.webdriver.common.by import By
from selenium.webdriver.remote.webdriver import WebDriver
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import Select, WebDriverWait

# IDs del menú SOL.
SIRE_N1 = "nivel1_60"
REGISTROS_N2 = "nivel2_60_2"
VENTAS_N3 = "nivel3_60_2_1"
GESTION_N4 = "nivel4_60_2_1_1_1"

APP_IFRAME = "iframeApplication"
APP_CONTENEDOR = "divContainerAplicacion"

PESTANA_PROPUESTA = "Propuesta del RVIE"


def _norm(texto: str) -> str:
    return " ".join((texto or "").split())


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


def _elemento(driver: WebDriver, by: str, valor: str):
    encontrados = driver.find_elements(by, valor)
    return encontrados[0] if encontrados else None


def _clic_js(driver: WebDriver, elemento) -> None:
    driver.execute_script(
        "arguments[0].scrollIntoView({block:'center'}); arguments[0].click();",
        elemento,
    )


def abrir_gestion_ventas_sunat(driver: WebDriver, timeout: int = 25) -> str:
    """Abre SIRE > Registros Electrónicos > Ventas > Gestión.

    Deja visible el panel de la aplicación (iframeApplication).
    """
    driver.switch_to.default_content()
    espera = WebDriverWait(driver, timeout)

    # Nivel 1: SIRE
    registros = _elemento(driver, By.ID, REGISTROS_N2)
    if registros is None or not _visible(driver, registros):
        sire = _elemento(driver, By.ID, SIRE_N1)
        if sire is None:
            raise RuntimeError("No se encontró el menú SIRE en el menú SOL.")
        _clic_js(driver, sire)
        espera.until(lambda d: _visible(d, _elemento(d, By.ID, REGISTROS_N2)))
        registros = _elemento(driver, By.ID, REGISTROS_N2)

    # Nivel 2: Registros Electrónicos
    ventas = _elemento(driver, By.ID, VENTAS_N3)
    if ventas is None or not _visible(driver, ventas):
        _clic_js(driver, registros)
        espera.until(lambda d: _visible(d, _elemento(d, By.ID, VENTAS_N3)))

    # Nivel 3: Registro de Ventas e Ingresos Electrónico
    _clic_js(driver, _elemento(driver, By.ID, VENTAS_N3))
    espera.until(EC.presence_of_element_located((By.ID, GESTION_N4)))
    time.sleep(1)

    # Nivel 4: Gestión de Ventas e Ingresos Electrónicos
    _clic_js(driver, _elemento(driver, By.ID, GESTION_N4))
    espera.until(
        lambda d: _visible(d, _elemento(d, By.ID, APP_CONTENEDOR))
    )
    return driver.current_url


def entrar_app_sunat(driver: WebDriver, timeout: int = 30) -> None:
    """Cambia el foco al iframe de la aplicación."""
    driver.switch_to.default_content()
    WebDriverWait(driver, timeout).until(
        EC.frame_to_be_available_and_switch_to_it((By.ID, APP_IFRAME))
    )


def cerrar_modal_sunat(driver: WebDriver, timeout: int = 8) -> bool:
    """Cierra un modal informativo si aparece. Devuelve True si cerró alguno."""
    modales = [
        m for m in driver.find_elements(By.CSS_SELECTOR, "ngb-modal-window")
        if m.is_displayed()
    ]
    if not modales:
        return False
    try:
        boton = WebDriverWait(driver, timeout).until(
            EC.element_to_be_clickable(
                (By.CSS_SELECTOR, "ngb-modal-window .modal-footer .btn")
            )
        )
        boton.click()
        WebDriverWait(driver, timeout).until(
            EC.invisibility_of_element_located((By.CSS_SELECTOR, "ngb-modal-window"))
        )
        return True
    except TimeoutException:
        return False


def _valor_ng(driver: WebDriver, select_id: str) -> str:
    valores = driver.find_elements(By.CSS_SELECTOR, f"#{select_id} .ng-value")
    return _norm(valores[0].text) if valores else ""


def _elegir_ng(driver: WebDriver, select_id: str, terminos: list[str],
               timeout: int = 20) -> str:
    """Elige en un ng-select la primera opción que contenga todos los términos."""
    actual = _valor_ng(driver, select_id).lower()
    if actual and all(t.lower() in actual for t in terminos):
        return _valor_ng(driver, select_id)

    contenedor = WebDriverWait(driver, timeout).until(
        EC.element_to_be_clickable(
            (By.CSS_SELECTOR, f"#{select_id} .ng-select-container")
        )
    )
    opciones_visibles = [
        o for o in driver.find_elements(By.CSS_SELECTOR, f"#{select_id} .ng-option")
        if o.is_displayed()
    ]
    if not opciones_visibles:
        contenedor.click()
        WebDriverWait(driver, timeout).until(
            lambda d: any(
                o.is_displayed()
                for o in d.find_elements(By.CSS_SELECTOR, f"#{select_id} .ng-option")
            )
        )

    opciones = driver.find_elements(By.CSS_SELECTOR, f"#{select_id} .ng-option")
    elegida = next(
        (
            o for o in opciones
            if all(t.lower() in _norm(o.text).lower() for t in terminos)
        ),
        None,
    )
    if elegida is None:
        disponibles = [_norm(o.text) for o in opciones]
        raise RuntimeError(
            f"No se encontró la opción {' '.join(terminos)} en {select_id}. "
            f"Disponibles: {disponibles}"
        )

    _clic_js(driver, elegida)
    WebDriverWait(driver, timeout).until(
        lambda d: all(t.lower() in _valor_ng(d, select_id).lower() for t in terminos)
    )
    return _valor_ng(driver, select_id)


def seleccionar_periodo_sunat(driver: WebDriver, anio: str, mes: str,
                              timeout: int = 25) -> dict:
    """Elige año y mes y pulsa Aceptar. Debe llamarse dentro del iframe."""
    WebDriverWait(driver, timeout).until(
        EC.presence_of_element_located((By.ID, "select-anio"))
    )

    valor_anio = _elegir_ng(driver, "select-anio", [anio, "presentado"], timeout)
    hora = time.strftime("%H:%M:%S")
    print(f"[{hora}] año: {valor_anio}")

    try:
        valor_mes = _elegir_ng(driver, "select-mes", [mes, "presentado"], timeout)
    except RuntimeError:
        valor_mes = _elegir_ng(driver, "select-mes", [mes], timeout)
    hora = time.strftime("%H:%M:%S")
    print(f"[{hora}] mes: {valor_mes}")

    boton = WebDriverWait(driver, timeout).until(
        EC.element_to_be_clickable((By.ID, "btn-aceptar"))
    )
    boton.click()

    # Las pestañas se habilitan cuando la consulta del período terminó.
    WebDriverWait(driver, 40).until(
        lambda d: "disabled"
        not in (
            d.find_element(By.ID, "nav-informacion-gestion").get_attribute("class")
            or ""
        )
    )
    time.sleep(2)
    return {"anio": valor_anio, "mes": valor_mes}


def abrir_pestana_sunat(driver: WebDriver, nombre: str, timeout: int = 30) -> None:
    """Abre una pestaña del módulo (Incluidos, Propuesta del RVIE, etc.)."""
    xpath = (
        f"//a[contains(@class,'nav-link')]"
        f"[contains(normalize-space(.),'{nombre}')]"
    )

    def habilitada(d):
        enlace = _elemento(d, By.XPATH, xpath)
        return enlace is not None and "disabled" not in (
            enlace.get_attribute("class") or ""
        )

    WebDriverWait(driver, timeout).until(habilitada)
    _clic_js(driver, driver.find_element(By.XPATH, xpath))
    WebDriverWait(driver, timeout).until(
        EC.visibility_of_element_located((By.CSS_SELECTOR, "table"))
    )
    time.sleep(2)


def _tabla_visible(driver: WebDriver):
    for tabla in driver.find_elements(By.TAG_NAME, "table"):
        if tabla.is_displayed():
            return tabla
    return None


def _total_registros(driver: WebDriver) -> int | None:
    for e in driver.find_elements(By.XPATH, "//*[contains(text(),'de un total')]"):
        if e.is_displayed():
            m = re.search(r"de un total(?:\s+de)?\s+([\d,]+)\s+registros", e.text)
            if m:
                return int(m.group(1).replace(",", ""))
    return None


def _encabezados(driver: WebDriver, tabla) -> tuple[list[str], list[tuple[str, int]]]:
    filas_thead = tabla.find_elements(By.CSS_SELECTOR, "thead tr")
    grupos: list[tuple[str, int]] = []
    if len(filas_thead) >= 2:
        for th in filas_thead[0].find_elements(By.XPATH, "./th|./td"):
            grupos.append((_norm(th.text), int(th.get_attribute("colspan") or 1)))
        headers = [
            _norm(th.text)
            for th in filas_thead[-1].find_elements(By.XPATH, "./th|./td")
        ]
    else:
        headers = [
            _norm(th.text)
            for th in filas_thead[0].find_elements(By.XPATH, "./th|./td")
        ]
    return headers, grupos


def extraer_propuesta_rvie_sunat(driver: WebDriver, anio: str, mes: str,
                                 timeout: int = 30) -> dict:
    """Periodo + Propuesta del RVIE: marca todo, expande y extrae la tabla.

    Devuelve periodo, grupos, headers, filas y totales.
    """
    entrar_app_sunat(driver, timeout)

    WebDriverWait(driver, timeout).until(
        EC.presence_of_element_located((By.ID, "select-anio"))
    )
    # El aviso "Mensaje Informativo" puede tardar un instante en aparecer.
    try:
        WebDriverWait(driver, 4).until(
            EC.visibility_of_element_located(
                (By.CSS_SELECTOR, "ngb-modal-window")
            )
        )
    except TimeoutException:
        pass
    cerrar_modal_sunat(driver, 8)

    periodo = seleccionar_periodo_sunat(driver, anio, mes, timeout)
    abrir_pestana_sunat(driver, PESTANA_PROPUESTA, timeout)

    # Expandir el listado al máximo disponible (100).
    selects = [s for s in driver.find_elements(By.TAG_NAME, "select") if s.is_displayed()]
    if selects:
        try:
            Select(selects[0]).select_by_visible_text("100")
            time.sleep(2)
        except Exception:
            pass

    total = _total_registros(driver)
    print(f"Propuesta RVIE: {total} registro(s) según la web")

    tabla = _tabla_visible(driver)
    if tabla is None:
        raise RuntimeError("No se encontró la tabla de la Propuesta del RVIE.")
    headers, grupos = _encabezados(driver, tabla)

    filas: list[list[str]] = []
    totales: list[str] | None = None
    paginas = 0

    while True:
        paginas += 1
        tabla = _tabla_visible(driver)

        # Seleccionar todos los registros de la página.
        for cb in tabla.find_elements(
            By.CSS_SELECTOR, "tbody tr:not(.fila-totales) input[type=checkbox]"
        ):
            if not cb.is_selected():
                _clic_js(driver, cb)
        time.sleep(0.4)

        for tr in tabla.find_elements(By.CSS_SELECTOR, "tbody tr"):
            valores = [_norm(td.text) for td in tr.find_elements(By.XPATH, "./td")]
            if "fila-totales" in (tr.get_attribute("class") or ""):
                totales = valores
            else:
                filas.append(valores)

        if total is not None and len(filas) >= total:
            break

        siguiente = next(
            (
                b for b in driver.find_elements(By.TAG_NAME, "button")
                if _norm(b.text) == "Siguiente" and b.is_displayed()
            ),
            None,
        )
        if siguiente is None or not siguiente.is_enabled() or paginas > 200:
            break
        siguiente.click()
        time.sleep(2)

    # Volver a la primera página para dejar la vista como estaba.
    anterior = next(
        (
            b for b in driver.find_elements(By.TAG_NAME, "button")
            if _norm(b.text) == "Anterior" and b.is_displayed()
        ),
        None,
    )
    while anterior is not None and anterior.is_enabled():
        anterior.click()
        time.sleep(1)
        anterior = next(
            (
                b for b in driver.find_elements(By.TAG_NAME, "button")
                if _norm(b.text) == "Anterior" and b.is_displayed()
            ),
            None,
        )

    print(f"Propuesta RVIE: {len(filas)} fila(s) extraída(s), "
          f"{len(headers)} columnas, totales: {'sí' if totales else 'no'}")

    return {
        "periodo": f"{periodo['anio']} / {periodo['mes']}",
        "grupos": grupos,
        "headers": headers,
        "filas": filas,
        "totales": totales,
    }
