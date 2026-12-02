"""Serve the bundled PriceBuddy Lovelace card."""

from __future__ import annotations

import logging
from pathlib import Path

from homeassistant.components.frontend import add_extra_js_url
from homeassistant.components.http import StaticPathConfig
from homeassistant.core import HomeAssistant
from homeassistant.loader import async_get_integration

from .const import CARD_FILENAME, CARD_URL_BASE, DOMAIN

_LOGGER = logging.getLogger(__name__)

DATA_FRONTEND_REGISTERED = f"{DOMAIN}_frontend_registered"
CARD_PATH = Path(__file__).parent / "frontend" / CARD_FILENAME


async def async_register_frontend(hass: HomeAssistant) -> None:
    """Serve the card file and tell the frontend to load it.

    Home Assistant calls async_setup once for each start, but a guard keeps a
    second call from registering the static path again. The static path
    cannot be removed, so the card stays registered when an entry unloads.
    """
    if hass.data.get(DATA_FRONTEND_REGISTERED):
        return
    if hass.http is None:
        _LOGGER.debug("The HTTP server is not running, so the card is not served")
        return

    url = f"{CARD_URL_BASE}/{CARD_FILENAME}"
    await hass.http.async_register_static_paths(
        [StaticPathConfig(url, str(CARD_PATH), cache_headers=True)]
    )

    # The version in the query string makes the browser load a new file after
    # each release, even though the file is cached.
    integration = await async_get_integration(hass, DOMAIN)
    add_extra_js_url(hass, f"{url}?v={integration.version}")

    hass.data[DATA_FRONTEND_REGISTERED] = True
