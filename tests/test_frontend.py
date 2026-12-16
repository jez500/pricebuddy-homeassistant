"""Tests for the bundled Lovelace card."""

from __future__ import annotations

import json
from pathlib import Path
import re
from unittest.mock import MagicMock

from homeassistant.components.frontend import DATA_EXTRA_MODULE_URL
from homeassistant.core import HomeAssistant
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.pricebuddy.lovelace import CARD_PATH, async_register_frontend

from .conftest import URL, MockApi

MANIFEST = Path(__file__).parents[1] / "custom_components" / "pricebuddy" / "manifest.json"
VERSION = json.loads(MANIFEST.read_text())["version"]
CARD_URL = "/pricebuddy/pricebuddy-deals-card.js"


async def _setup_two_entries(
    hass: HomeAssistant, mock_api: MockApi, config_entry: MockConfigEntry
) -> MockConfigEntry:
    mock_api()
    config_entry.add_to_hass(hass)
    second = MockConfigEntry(
        domain="pricebuddy",
        title="PriceBuddy (Other)",
        unique_id=f"{URL}#2",
        data={"url": URL, "api_token": "2|other", "verify_ssl": True},
    )
    second.add_to_hass(hass)
    await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()
    return second


async def test_card_is_registered_once(
    hass: HomeAssistant, mock_api: MockApi, config_entry: MockConfigEntry, mock_frontend: MagicMock
) -> None:
    """Two entries and a reload register the card one time."""
    await _setup_two_entries(hass, mock_api, config_entry)
    await hass.config_entries.async_reload(config_entry.entry_id)
    await hass.async_block_till_done()

    mock_frontend.async_register_static_paths.assert_awaited_once()
    (paths,) = mock_frontend.async_register_static_paths.await_args.args
    assert len(paths) == 1
    assert paths[0].url_path == CARD_URL
    assert paths[0].path == str(CARD_PATH)
    assert paths[0].cache_headers is True

    assert hass.data[DATA_EXTRA_MODULE_URL] == {f"{CARD_URL}?v={VERSION}"}


async def test_second_call_does_nothing(hass: HomeAssistant, mock_frontend: MagicMock) -> None:
    """A second call to the register function does not register again."""
    await async_register_frontend(hass)
    await async_register_frontend(hass)
    mock_frontend.async_register_static_paths.assert_awaited_once()


async def test_no_http_server(hass: HomeAssistant) -> None:
    """Without an HTTP server, the integration skips the card and does not fail."""
    hass.http = None
    await async_register_frontend(hass)
    assert hass.data[DATA_EXTRA_MODULE_URL] == set()


def test_card_file_is_bundled() -> None:
    """The built card ships inside the integration and imports nothing at runtime."""
    source = CARD_PATH.read_text()
    assert "pricebuddy-deals-card" in source
    assert "pricebuddy-product-card" in source
    assert "customCards" in source
    assert len(source.encode()) < 60 * 1024
    # One self-contained module: Lit is bundled, and nothing loads at runtime.
    assert not re.search(r"(^|[;}\n])\s*import\s*[{\"*\w]", source)
    assert not re.search(r"\bimport\(", source)
    assert "https://cdn" not in source and "unpkg.com" not in source
