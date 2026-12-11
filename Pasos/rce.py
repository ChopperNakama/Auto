"""Pasos del módulo SIRE: Registro de Compras -> Propuesta del RCE."""

import re
import time

from selenium.common.exceptions import TimeoutException
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.remote.webdriver import WebDriver
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import Select, WebDriverWait

from .rvie import (
    APP_CONTENEDOR,
    REGISTROS_N2,
    SIRE_N1,
    _clic_js,
    _elemento,
    _encabezados,
    _norm,
    _tabla_visible,
    _visible,
    entrar_app_sunat,
)

# IDs del menú SOL: Registro de Compras Electrónico > Gestión de Compras.
COMPRAS_N3 = "nivel3_60_2_2"
GESTION_COMPRAS_N4 = "nivel4_60_2_2_1_1"

PESTANA_PROPUESTA_RCE = "Propuesta del RCE"


def abrir_gestion_compras_sunat(driver: WebDriver, timeout: int = 25) -> str:
    """Abre SIRE > Registros Electrónicos > Compras > Gestión de Compras.

    Deja visible el panel de la aplicación (iframeApplication). El
    comportamiento es idempotente: si el submenú ya está abierto, no
    vuelve a hacer clic en los niveles ya expandidos.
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
    compras = _elemento(driver, By.ID, COMPRAS_N3)
    if compras is None or not _visible(driver, compras):
        _clic_js(driver, registros)
        espera.until(lambda d: _visible(d, _elemento(d, By.ID, COMPRAS_N3)))

    # Nivel 3: Registro de Compras Electrónico
    _clic_js(driver, _elemento(driver, By.ID, COMPRAS_N3))
    espera.until(EC.presence_of_element_located((By.ID, GESTION_COMPRAS_N4)))
    time.sleep(1)

    # Nivel 4: Gestión de Compras
    _clic_js(driver, _elemento(driver, By.ID, GESTION_COMPRAS_N4))
    espera.until(lambda d: _visible(d, _elemento(d, By.ID, APP_CONTENEDOR)))
    return driver.current_url


def _cerrar_modal_compras(driver: WebDriver, timeout: int = 8) -> bool:
    """Cierra el modal 'Mensaje informativo' de Compras si aparece."""
    modales = [
        m
        for m in driver.find_elements(By.CSS_SELECTOR, "ngb-modal-window")
        if m.is_displayed()
    ]
    if not modales:
        return False
    for boton in modales[0].find_elements(By.TAG_NAME, "button"):
        if _norm(boton.text) == "Aceptar" and boton.is_displayed():
            _clic_js(driver, boton)
            try:
                WebDriverWait(driver, timeout).until(
                    EC.invisibility_of_element_located(
                        (By.CSS_SELECTOR, "ngb-modal-window")
                    )
                )
            except TimeoutException:
                pass
            time.sleep(1)
            return True
    return False


def _valor_ng_compras(driver: WebDriver, formcontrolname: str) -> str:
    ng = _ng_compras(driver, formcontrolname)
    if ng is None:
        return ""
    valores = ng.find_elements(By.CSS_SELECTOR, ".ng-value")
    return _norm(valores[0].text) if valores else ""


def _ng_compras(driver: WebDriver, formcontrolname: str):
    selector = f'ng-select[formcontrolname="{formcontrolname}"]'
    for ng in driver.find_elements(By.CSS_SELECTOR, selector):
        if ng.is_displayed():
            return ng
    return None


def _opciones_compras(driver: WebDriver) -> list:
    """Opciones visibles del panel desplegable (está fuera del ng-select)."""
    return [
        o
        for o in driver.find_elements(By.CSS_SELECTOR, ".ng-option")
        if o.is_displayed() and _norm(o.text).lower() != "no items found"
    ]


def _limpiar_buscador(driver: WebDriver, entrada) -> None:
    """Vacía el texto de búsqueda residual del ng-select.

    En macOS Chrome seleccionar todo es Cmd+A; en otros sistemas, Ctrl+A.
    Se prueban ambos y, si el texto persiste, se limpia vía JS.
    """
    if not (entrada.get_attribute("value") or ""):
        return
    for tecla in (Keys.COMMAND, Keys.CONTROL):
        entrada.send_keys(tecla + "a")
        entrada.send_keys(Keys.BACKSPACE)
        time.sleep(0.8)
        if not (entrada.get_attribute("value") or ""):
            return
    driver.execute_script(
        """
        const el = arguments[0];
        const setter = Object.getOwnPropertyDescriptor(
            window.HTMLInputElement.prototype, 'value').set;
        setter.call(el, '');
        el.dispatchEvent(new Event('input', {bubbles: true}));
        """,
        entrada,
    )
    time.sleep(0.8)


def _elegir_ng_compras(driver: WebDriver, formcontrolname: str,
                       terminos: list[str], buscar: str | None = None,
                       timeout: int = 20) -> str:
    """Elige en un ng-select de Compras la opción que cumpla los términos.

    Estos ng-select no tienen id: se localizan por ``formcontrolname``
    (``anio`` / ``mes``). Hay que hacer clic real en el input para que
    se abra el panel, y limpiar cualquier búsqueda anterior.
    """
    actual = _valor_ng_compras(driver, formcontrolname)
    if actual and all(t.lower() in actual.lower() for t in terminos):
        return actual

    ng = WebDriverWait(driver, timeout).until(
        lambda d: _ng_compras(d, formcontrolname)
    )
    entrada = ng.find_element(By.CSS_SELECTOR, ".ng-input input")
    try:
        entrada.click()
    except Exception:
        _clic_js(driver, entrada)
    time.sleep(0.8)
    _limpiar_buscador(driver, entrada)
    time.sleep(1)

    def buscar_opcion() -> object | None:
        opciones = _opciones_compras(driver)
        elegida = next(
            (
                o
                for o in opciones
                if all(t.lower() in _norm(o.text).lower() for t in terminos)
            ),
            None,
        )
        if elegida is None:
            elegida = next(
                (o for o in opciones if terminos[0].lower() in _norm(o.text).lower()),
                None,
            )
        return elegida

    elegida = buscar_opcion()
    if elegida is None and buscar:
        entrada.send_keys(buscar)
        time.sleep(1.5)
        elegida = buscar_opcion()

    if elegida is None:
        disponibles = [_norm(o.text) for o in _opciones_compras(driver)]
        raise RuntimeError(
            f"No se encontró la opción {' '.join(terminos)} en el selector "
            f"'{formcontrolname}'. Disponibles: {disponibles}"
        )

    try:
        elegida.click()
    except Exception:
        _clic_js(driver, elegida)

    WebDriverWait(driver, timeout).until(
        lambda d: terminos[0].lower()
        in _valor_ng_compras(d, formcontrolname).lower()
    )
    time.sleep(1)
    return _valor_ng_compras(driver, formcontrolname)


def seleccionar_periodo_compras_sunat(driver: WebDriver, anio: str, mes: str,
                                      timeout: int = 25) -> dict:
    """Elige año y mes en Compras y pulsa Aceptar. Debe llamarse en el iframe."""
    WebDriverWait(driver, timeout).until(
        EC.presence_of_element_located(
            (By.CSS_SELECTOR, 'ng-select[formcontrolname="anio"]')
        )
    )

    valor_anio = _elegir_ng_compras(
        driver, "anio", [anio, "presentado"], buscar=anio, timeout=timeout
    )
    print(f"[{time.strftime('%H:%M:%S')}] año: {valor_anio}")

    _cerrar_modal_compras(driver)
    try:
        valor_mes = _elegir_ng_compras(
            driver, "mes", [mes, "presentado"], buscar=mes, timeout=timeout
        )
    except RuntimeError:
        valor_mes = _elegir_ng_compras(
            driver, "mes", [mes], buscar=mes, timeout=timeout
        )
    print(f"[{time.strftime('%H:%M:%S')}] mes: {valor_mes}")

    boton = WebDriverWait(driver, timeout).until(
        EC.element_to_be_clickable((By.ID, "btn-aceptar"))
    )
    boton.click()

    # Las pestañas se habilitan cuando la consulta del período terminó.
    WebDriverWait(driver, 40).until(
        lambda d: any(
            "disabled" not in (a.get_attribute("class") or "")
            for a in d.find_elements(By.CSS_SELECTOR, "a.nav-link")
            if a.is_displayed()
        )
    )
    time.sleep(2)
    return {"anio": valor_anio, "mes": valor_mes}


def _abrir_pestana_propuesta_rce(driver: WebDriver, timeout: int = 30) -> None:
    """Abre la pestaña 'Propuesta del RCE' (exacta, no 'Resumen Propuesta RCE')."""
    def enlace_propuesta(d):
        for a in d.find_elements(By.CSS_SELECTOR, "a.nav-link"):
            if _norm(a.text).startswith(PESTANA_PROPUESTA_RCE):
                return a
        return None

    def habilitada(d):
        enlace = enlace_propuesta(d)
        return enlace is not None and "disabled" not in (
            enlace.get_attribute("class") or ""
        )

    WebDriverWait(driver, timeout).until(habilitada)
    enlace = enlace_propuesta(driver)
    if "active" not in (enlace.get_attribute("class") or ""):
        _clic_js(driver, enlace)
    WebDriverWait(driver, timeout).until(
        EC.visibility_of_element_located((By.CSS_SELECTOR, "table"))
    )
    time.sleep(2)


def _total_registros_rce(driver: WebDriver) -> int | None:
    for e in driver.find_elements(By.XPATH, "//*[contains(text(),'de un total')]"):
        if e.is_displayed():
            m = re.search(r"de un total(?:\s+de)?\s+([\d,]+)\s+registros", e.text)
            if m:
                return int(m.group(1).replace(",", ""))
    return None


def _leer_totales_tfoot(driver: WebDriver, n_columnas: int) -> list[str]:
    """Lee la fila de totales del <tfoot>, alineada por columna."""
    totales: list[str] = []
    tabla = _tabla_visible(driver)
    if tabla is None:
        return totales
    for tf in tabla.find_elements(By.TAG_NAME, "tfoot"):
        for tr in tf.find_elements(By.XPATH, "./tr"):
            fila: list[str] = []
            for celda in tr.find_elements(By.XPATH, "./td|./th"):
                span = int(celda.get_attribute("colspan") or 1)
                fila.append(_norm(celda.text))
                fila.extend([""] * (span - 1))
            if any(fila):
                totales = fila
    if len(totales) < n_columnas:
        totales = totales + [""] * (n_columnas - len(totales))
    return totales


def _boton_paginacion(driver: WebDriver, nombre: str):
    for b in driver.find_elements(By.TAG_NAME, "button"):
        if b.is_displayed() and _norm(b.text) == nombre:
            return b
    return None


def extraer_propuesta_rce_sunat(driver: WebDriver, anio: str, mes: str,
                                timeout: int = 30) -> dict:
    """Periodo + Propuesta del RCE: marca todo, expande y extrae la tabla.

    Devuelve periodo, grupos, headers, filas y totales (fila del tfoot,
    alineada por columna y rellenada hasta el nº de columnas).
    """
    entrar_app_sunat(driver, timeout)

    WebDriverWait(driver, timeout).until(
        EC.presence_of_element_located(
            (By.CSS_SELECTOR, 'ng-select[formcontrolname="anio"]')
        )
    )
    # El aviso "Mensaje informativo" puede tardar un instante en aparecer.
    try:
        WebDriverWait(driver, 4).until(
            EC.visibility_of_element_located(
                (By.CSS_SELECTOR, "ngb-modal-window")
            )
        )
    except TimeoutException:
        pass
    _cerrar_modal_compras(driver)

    periodo = seleccionar_periodo_compras_sunat(driver, anio, mes, timeout)
    _cerrar_modal_compras(driver)
    _abrir_pestana_propuesta_rce(driver, timeout)

    # Expandir el listado al máximo disponible (100) para verlos todos.
    selects = [s for s in driver.find_elements(By.TAG_NAME, "select") if s.is_displayed()]
    if selects:
        try:
            Select(selects[0]).select_by_visible_text("100")
            time.sleep(2)
        except Exception:
            pass

    total = _total_registros_rce(driver)
    print(f"Propuesta RCE: {total} registro(s) según la web")

    tabla = _tabla_visible(driver)
    if tabla is None:
        raise RuntimeError("No se encontró la tabla de la Propuesta del RCE.")
    headers, grupos = _encabezados(driver, tabla)
    totales = _leer_totales_tfoot(driver, len(headers))

    filas: list[list[str]] = []
    paginas = 0

    while True:
        paginas += 1
        tabla = _tabla_visible(driver)

        # Seleccionar todos los registros de la página.
        for cb in tabla.find_elements(
            By.CSS_SELECTOR, "tbody tr input[type=checkbox]"
        ):
            if not cb.is_selected():
                _clic_js(driver, cb)
        time.sleep(0.4)

        for tr in tabla.find_elements(By.CSS_SELECTOR, "tbody tr"):
            if "total" in (tr.get_attribute("class") or "").lower():
                continue
            valores = [_norm(td.text) for td in tr.find_elements(By.XPATH, "./td")]
            if valores:
                filas.append(valores)

        if total is not None and len(filas) >= total:
            break

        siguiente = _boton_paginacion(driver, "Siguiente")
        if siguiente is None or not siguiente.is_enabled() or paginas > 200:
            break
        siguiente.click()
        time.sleep(2)

    # Volver a la primera página para dejar la vista como estaba.
    anterior = _boton_paginacion(driver, "Anterior")
    while anterior is not None and anterior.is_enabled():
        anterior.click()
        time.sleep(1)
        anterior = _boton_paginacion(driver, "Anterior")

    # Releer totales ya con todo seleccionado (por si la web los recalcula).
    totales_actuales = _leer_totales_tfoot(driver, len(headers))
    if any(totales_actuales):
        totales = totales_actuales

    print(f"Propuesta RCE: {len(filas)} fila(s) extraída(s), "
          f"{len(headers)} columnas, totales: {'sí' if any(totales) else 'no'}")

    return {
        "periodo": f"{periodo['anio']} / {periodo['mes']}",
        "grupos": grupos,
        "headers": headers,
        "filas": filas,
        "totales": totales,
    }
