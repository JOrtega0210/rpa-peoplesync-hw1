"""Construcción del WebDriver de Chrome.

Orden de resolución del driver (para poder correr fuera del entorno de
desarrollo sin depender de una versión de chromedriver fijada a mano):
    1. Si se configura CHROMEDRIVER_PATH -> se usa esa ruta directamente.
    2. Si no, se intenta webdriver-manager (descarga/cachea automáticamente
       el chromedriver correspondiente a la versión de Chrome instalada).
    3. Si webdriver-manager falla (sin internet, API no disponible, etc.),
       se cae al Selenium Manager incorporado en Selenium >= 4.6 (no requiere
       configuración adicional, Selenium resuelve el driver por su cuenta).

Nota sobre versión de Chrome: este bot fue probado contra Google Chrome
151.x. webdriver-manager y el Selenium Manager resuelven automáticamente
la versión de chromedriver compatible con el Chrome instalado en la
máquina, por lo que no debería requerirse ajuste manual salvo entornos
sin acceso a internet (en cuyo caso usar CHROMEDRIVER_PATH).
"""

from __future__ import annotations

import logging
from typing import Optional

from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service


def build_chrome_driver(
    headless: bool,
    implicit_wait_seconds: int,
    chromedriver_path: Optional[str],
    logger: logging.Logger,
) -> webdriver.Chrome:
    options = Options()
    if headless:
        options.add_argument("--headless=new")
    options.add_argument("--window-size=1400,1000")
    options.add_argument("--disable-notifications")
    options.add_argument("--disable-infobars")
    options.add_experimental_option("excludeSwitches", ["enable-logging"])

    service: Optional[Service] = None

    if chromedriver_path:
        logger.info("Usando chromedriver configurado manualmente: %s", chromedriver_path)
        service = Service(executable_path=chromedriver_path)
    else:
        try:
            from webdriver_manager.chrome import ChromeDriverManager

            driver_path = ChromeDriverManager().install()
            logger.info("chromedriver gestionado por webdriver-manager: %s", driver_path)
            service = Service(executable_path=driver_path)
        except Exception as exc:  # noqa: BLE001 - fallback intencional
            logger.warning(
                "webdriver-manager falló (%s). Se usará el Selenium Manager "
                "incorporado como último recurso.",
                exc,
            )
            service = None

    driver = webdriver.Chrome(service=service, options=options) if service else webdriver.Chrome(options=options)
    driver.implicitly_wait(implicit_wait_seconds)
    return driver
