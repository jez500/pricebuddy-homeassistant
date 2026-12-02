"""Base entities for PriceBuddy."""

from __future__ import annotations

from collections.abc import Callable, Iterable

from homeassistant.core import callback
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.entity import Entity
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .api import Product
from .const import DOMAIN
from .coordinator import PriceBuddyConfigEntry, PriceBuddyCoordinator

# Home Assistant 2026.8 links a device to its parent by device id. Older
# versions link by the identifier of the parent.
_HAS_VIA_DEVICE_ID = "via_device_id" in DeviceInfo.__annotations__


def hub_device_identifier(entry: PriceBuddyConfigEntry) -> tuple[str, str]:
    """Return the device identifier of the PriceBuddy instance."""
    return (DOMAIN, entry.entry_id)


def product_device_identifier(
    entry: PriceBuddyConfigEntry, product_id: int
) -> tuple[str, str]:
    """Return the device identifier of one product."""
    return (DOMAIN, f"{entry.entry_id}_product_{product_id}")


class PriceBuddyHubEntity(CoordinatorEntity[PriceBuddyCoordinator]):
    """An entity that belongs to the PriceBuddy instance device."""

    _attr_has_entity_name = True

    def __init__(self, coordinator: PriceBuddyCoordinator, key: str) -> None:
        """Initialize the entity."""
        super().__init__(coordinator)
        entry = coordinator.config_entry
        self._attr_unique_id = f"{entry.entry_id}_{key}"
        self._attr_translation_key = key
        self._attr_device_info = DeviceInfo(
            identifiers={hub_device_identifier(entry)},
            name="PriceBuddy",
            manufacturer="PriceBuddy",
            entry_type=DeviceEntryType.SERVICE,
            configuration_url=coordinator.client.base_url,
        )


class PriceBuddyProductEntity(CoordinatorEntity[PriceBuddyCoordinator]):
    """An entity that belongs to one product device."""

    _attr_has_entity_name = True

    def __init__(self, coordinator: PriceBuddyCoordinator, product_id: int, key: str) -> None:
        """Initialize the entity."""
        super().__init__(coordinator)
        entry = coordinator.config_entry
        self.product_id = product_id
        self._attr_unique_id = f"{entry.entry_id}_product_{product_id}_{key}"
        self._attr_translation_key = key
        product = coordinator.data.products[product_id]
        device_info = DeviceInfo(
            identifiers={product_device_identifier(entry, product_id)},
            name=product.title,
            manufacturer="PriceBuddy",
            model="Tracked product",
            configuration_url=coordinator.client.product_url(product_id),
        )
        if _HAS_VIA_DEVICE_ID:
            if coordinator.hub_device_id:
                device_info["via_device_id"] = coordinator.hub_device_id
        else:
            device_info["via_device"] = hub_device_identifier(entry)  # type: ignore[typeddict-unknown-key]
        self._attr_device_info = device_info

    @property
    def product(self) -> Product:
        """Return the product data of the last poll."""
        return self.coordinator.data.products[self.product_id]

    @property
    def available(self) -> bool:
        """Return True when the last poll succeeded and included the product."""
        return super().available and self.product_id in self.coordinator.data.products


def async_setup_product_entities(
    entry: PriceBuddyConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
    factory: Callable[[PriceBuddyCoordinator, int], Iterable[Entity]],
) -> None:
    """Add entities for each product, and for products that a later poll finds."""
    coordinator = entry.runtime_data
    known: set[int] = set()

    @callback
    def _add_new_products() -> None:
        current = set(coordinator.data.products)
        # The stale-device cleanup removes the entities of a deleted product.
        # Forget its id, so the entities come back if the product returns.
        known.intersection_update(current)
        new_ids = current - known
        if not new_ids:
            return
        known.update(new_ids)
        async_add_entities(
            entity
            for product_id in sorted(new_ids)
            for entity in factory(coordinator, product_id)
        )

    _add_new_products()
    entry.async_on_unload(coordinator.async_add_listener(_add_new_products))
