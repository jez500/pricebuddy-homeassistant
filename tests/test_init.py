"""Tests for PriceBuddy setup, entities and events."""

from __future__ import annotations

from datetime import timedelta

from freezegun.api import FrozenDateTimeFactory
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr, entity_registry as er
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_capture_events,
    async_fire_time_changed,
)

from custom_components.pricebuddy.const import DOMAIN, EVENT_NEW_DEAL, EVENT_PRICE_DROP

from .conftest import MockApi, default_products, listing, product


async def _setup(hass: HomeAssistant, entry: MockConfigEntry) -> None:
    entry.add_to_hass(hass)
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()


async def _poll(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    freezer.tick(timedelta(minutes=16))
    async_fire_time_changed(hass)
    # The coordinator polls in a background task.
    await hass.async_block_till_done(wait_background_tasks=True)


async def test_setup_creates_entities(
    hass: HomeAssistant, mock_api: MockApi, config_entry: MockConfigEntry
) -> None:
    """Setup creates hub sensors and the entities of each product."""
    mock_api()
    await _setup(hass, config_entry)
    assert config_entry.state is ConfigEntryState.LOADED

    assert hass.states.get("sensor.pricebuddy_tracked_products").state == "3"
    good = hass.states.get("sensor.pricebuddy_good_deals")
    assert good.state == "1"
    assert good.attributes["products"][0]["title"] == "Hard Drive"
    assert good.attributes["products"][0]["store"] == "Store B"
    assert good.attributes["products"][0]["trend"] == "lowest"
    assert good.attributes["products"][0]["entity_id"] == "sensor.hard_drive_price"
    assert hass.states.get("sensor.pricebuddy_target_price_reached").state == "1"
    assert hass.states.get("sensor.pricebuddy_needs_attention").state == "0"

    price = hass.states.get("sensor.hard_drive_price")
    assert price.state == "189.0"
    assert price.attributes["unit_of_measurement"] == "AUD"
    assert price.attributes["store"] == "Store B"
    assert price.attributes["entity_picture"] == "https://img.example/1.jpg"
    assert price.attributes["product_url"] == "http://pricebuddy.local/admin/products/1"
    assert len(price.attributes["listings"]) == 2
    assert price.attributes["title"] == "Hard Drive"
    assert price.attributes["store_count"] == 2
    assert price.attributes["lowest_price"] == 189.0
    assert price.attributes["average_price"] == 251.5
    assert price.attributes["highest_price"] == 320.0
    assert price.attributes["verdict"] == "great"
    assert price.attributes["all_time_low"] is True
    assert price.attributes["percent_cheaper_than"] == 100
    # A product without insights has no statistics attributes.
    assert "verdict" not in hass.states.get("sensor.rum_1l_price").attributes
    updated = hass.states.get("sensor.hard_drive_last_update")
    assert updated.state == "2026-12-01T19:00:30+00:00"

    assert hass.states.get("sensor.rum_1l_price").state == "52.0"
    assert hass.states.get("sensor.rum_1l_best_store").state == "Bottle Shop"
    assert hass.states.get("sensor.liqueur_price").state == "unknown"
    assert hass.states.get("sensor.hard_drive_trend").state == "lowest"

    assert hass.states.get("binary_sensor.hard_drive_good_deal").state == "on"
    assert hass.states.get("binary_sensor.rum_1l_good_deal").state == "off"
    assert hass.states.get("binary_sensor.hard_drive_target_price_reached").state == "on"
    assert hass.states.get("binary_sensor.rum_1l_target_price_reached").state == "off"
    assert hass.states.get("binary_sensor.liqueur_target_price_reached").state == "unknown"
    assert hass.states.get("binary_sensor.liqueur_in_stock").state == "off"

    device_registry = dr.async_get(hass)
    device = device_registry.async_get_device_by_identifier(
        (DOMAIN, f"{config_entry.entry_id}_product_1"), config_entry.entry_id
    )
    assert device.name == "Hard Drive"
    assert device.configuration_url == "http://pricebuddy.local/admin/products/1"
    hub = device_registry.async_get_device_by_identifier(
        (DOMAIN, config_entry.entry_id), config_entry.entry_id
    )
    assert device.via_device_id == hub.id


async def test_old_pricebuddy_without_segments(
    hass: HomeAssistant, mock_api: MockApi, config_entry: MockConfigEntry
) -> None:
    """A PriceBuddy version without the segment filter still works."""
    mock_api(segments_status=400)
    await _setup(hass, config_entry)

    assert config_entry.state is ConfigEntryState.LOADED
    assert hass.states.get("sensor.hard_drive_price").state == "189.0"
    assert hass.states.get("sensor.pricebuddy_good_deals") is None
    assert hass.states.get("binary_sensor.hard_drive_good_deal") is None


async def test_bad_token_starts_reauth(
    hass: HomeAssistant, mock_api: MockApi, aioclient_mock, config_entry: MockConfigEntry
) -> None:
    """A rejected token starts the re-authentication flow."""
    aioclient_mock.get("http://pricebuddy.local/api/products", status=401)
    await _setup(hass, config_entry)

    assert config_entry.state is ConfigEntryState.SETUP_ERROR
    flows = hass.config_entries.flow.async_progress()
    assert [flow["context"]["source"] for flow in flows] == ["reauth"]


async def test_events_and_new_products(
    hass: HomeAssistant,
    mock_api: MockApi,
    config_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
) -> None:
    """A poll fires events for drops and new deals, and adds new products."""
    mock_api()
    await _setup(hass, config_entry)
    drops = async_capture_events(hass, EVENT_PRICE_DROP)
    deals = async_capture_events(hass, EVENT_NEW_DEAL)

    products = default_products()
    products[1]["price_cache"][1]["price"] = 44.0  # Rum drops from 52 to 44.
    products.append(product(4, "Headphones", [listing(price=300.0, unit_price=300.0)]))
    mock_api(
        products=products, segments={"good": [1, 2], "lowest": [1], "alerts": [], "attention": []}
    )
    await _poll(hass, freezer)

    assert len(drops) == 1
    assert drops[0].data["title"] == "Rum 1L"
    assert drops[0].data["previous_price"] == 52.0
    assert drops[0].data["price"] == 44.0
    assert drops[0].data["drop"] == 8.0
    assert drops[0].data["store"] == "Bottle Shop"

    assert [(event.data["product_id"], event.data["deal"]) for event in deals] == [(2, "good")]

    assert hass.states.get("sensor.headphones_price").state == "300.0"
    assert hass.states.get("binary_sensor.rum_1l_target_price_reached").state == "on"


async def test_deleted_product_is_removed(
    hass: HomeAssistant,
    mock_api: MockApi,
    config_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
) -> None:
    """A product deleted in PriceBuddy loses its device and entities."""
    mock_api()
    await _setup(hass, config_entry)
    device_registry = dr.async_get(hass)
    identifier = (DOMAIN, f"{config_entry.entry_id}_product_3")
    assert (
        device_registry.async_get_device_by_identifier(identifier, config_entry.entry_id)
        is not None
    )

    mock_api(products=default_products()[:2])
    await _poll(hass, freezer)

    assert device_registry.async_get_device_by_identifier(identifier, config_entry.entry_id) is None
    assert er.async_get(hass).async_get("sensor.liqueur_price") is None
    assert hass.states.get("sensor.pricebuddy_tracked_products").state == "2"


async def test_unload(
    hass: HomeAssistant, mock_api: MockApi, config_entry: MockConfigEntry
) -> None:
    """The entry unloads."""
    mock_api()
    await _setup(hass, config_entry)
    assert await hass.config_entries.async_unload(config_entry.entry_id)
    assert config_entry.state is ConfigEntryState.NOT_LOADED


async def test_insights_are_cached_until_the_product_changes(
    hass: HomeAssistant,
    mock_api: MockApi,
    aioclient_mock,
    config_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
) -> None:
    """A poll reads insights again only for products with a new updated_at."""
    mock_api()
    await _setup(hass, config_entry)
    detail_calls = [call for call in aioclient_mock.mock_calls if "/api/products/" in str(call[1])]
    assert len(detail_calls) == 3

    products = default_products()
    products[0]["updated_at"] = "2026-12-02T09:00:00.000000Z"
    mock_api(products=products)
    await _poll(hass, freezer)

    detail_calls = [call for call in aioclient_mock.mock_calls if "/api/products/" in str(call[1])]
    assert [str(call[1].path) for call in detail_calls] == ["/api/products/1"]
    assert hass.states.get("sensor.hard_drive_price").attributes["verdict"] == "great"


async def test_token_without_detail_ability(
    hass: HomeAssistant, mock_api: MockApi, config_entry: MockConfigEntry
) -> None:
    """A token that cannot read product details still sets up, without statistics."""
    mock_api(insights_status=403)
    await _setup(hass, config_entry)

    assert config_entry.state is ConfigEntryState.LOADED
    price = hass.states.get("sensor.hard_drive_price")
    assert price.state == "189.0"
    assert "verdict" not in price.attributes
    assert config_entry.runtime_data.insights_supported is False
