"""The PriceBuddy integration."""

from __future__ import annotations

from datetime import timedelta

from homeassistant.const import CONF_API_TOKEN, CONF_URL, CONF_VERIFY_SSL, Platform
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import config_validation as cv, device_registry as dr
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.typing import ConfigType

from .api import PriceBuddyClient
from .const import CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL_MINUTES, DOMAIN
from .coordinator import PriceBuddyConfigEntry, PriceBuddyCoordinator
from .entity import hub_device_identifier, product_device_identifier
from .lovelace import async_register_frontend

PLATFORMS: list[Platform] = [Platform.BINARY_SENSOR, Platform.SENSOR]

CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Set up the parts of PriceBuddy that all config entries share."""
    await async_register_frontend(hass)
    return True


async def async_setup_entry(hass: HomeAssistant, entry: PriceBuddyConfigEntry) -> bool:
    """Set up PriceBuddy from a config entry."""
    session = async_get_clientsession(hass, verify_ssl=entry.data.get(CONF_VERIFY_SSL, True))
    client = PriceBuddyClient(session, entry.data[CONF_URL], entry.data[CONF_API_TOKEN])

    minutes = entry.options.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL_MINUTES)
    coordinator = PriceBuddyCoordinator(hass, entry, client, timedelta(minutes=minutes))
    await coordinator.async_config_entry_first_refresh()

    entry.runtime_data = coordinator

    # Register the instance device first. The product devices link to it.
    hub = dr.async_get(hass).async_get_or_create(
        config_entry_id=entry.entry_id,
        identifiers={hub_device_identifier(entry)},
        name="PriceBuddy",
        manufacturer="PriceBuddy",
        entry_type=dr.DeviceEntryType.SERVICE,
        configuration_url=client.base_url,
    )
    coordinator.hub_device_id = hub.id

    @callback
    def _remove_stale_devices() -> None:
        """Remove the devices of products that PriceBuddy no longer has."""
        if not coordinator.last_update_success:
            return
        device_registry = dr.async_get(hass)
        current = {
            product_device_identifier(entry, product_id)
            for product_id in coordinator.data.products
        }
        for device in dr.async_entries_for_config_entry(device_registry, entry.entry_id):
            product_ids = {
                identifier
                for identifier in device.identifiers
                if identifier[0] == DOMAIN and "_product_" in identifier[1]
            }
            if product_ids and not product_ids & current:
                device_registry.async_update_device(
                    device.id, remove_config_entry_id=entry.entry_id
                )

    entry.async_on_unload(coordinator.async_add_listener(_remove_stale_devices))

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    _remove_stale_devices()
    return True


async def async_unload_entry(hass: HomeAssistant, entry: PriceBuddyConfigEntry) -> bool:
    """Unload a config entry."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
