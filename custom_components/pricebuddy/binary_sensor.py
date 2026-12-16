"""Binary sensors for PriceBuddy."""

from __future__ import annotations

from collections.abc import Callable, Iterable
from dataclasses import dataclass

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
    BinarySensorEntityDescription,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .api import Product
from .const import SEGMENT_ATTENTION, SEGMENT_GOOD, SEGMENT_LOWEST
from .coordinator import PriceBuddyConfigEntry, PriceBuddyCoordinator, PriceBuddyData
from .entity import PriceBuddyProductEntity, async_setup_product_entities

PARALLEL_UPDATES = 0


@dataclass(frozen=True, kw_only=True)
class ProductBinarySensorDescription(BinarySensorEntityDescription):
    """Describe a binary sensor of one product."""

    is_on_fn: Callable[[PriceBuddyData, Product], bool | None]
    needs_segments: bool = False


PRODUCT_BINARY_SENSORS: tuple[ProductBinarySensorDescription, ...] = (
    ProductBinarySensorDescription(
        key="good_deal",
        is_on_fn=lambda data, product: data.in_segment(SEGMENT_GOOD, product.id),
        needs_segments=True,
    ),
    ProductBinarySensorDescription(
        key="lowest_price",
        is_on_fn=lambda data, product: data.in_segment(SEGMENT_LOWEST, product.id),
        needs_segments=True,
    ),
    ProductBinarySensorDescription(
        key="target_reached",
        is_on_fn=lambda data, product: product.target_reached,
    ),
    ProductBinarySensorDescription(
        key="in_stock",
        is_on_fn=lambda data, product: product.in_stock,
    ),
    ProductBinarySensorDescription(
        key="needs_attention",
        device_class=BinarySensorDeviceClass.PROBLEM,
        is_on_fn=lambda data, product: data.in_segment(SEGMENT_ATTENTION, product.id),
        needs_segments=True,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: PriceBuddyConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up PriceBuddy binary sensors."""
    supported = entry.runtime_data.data.segments_supported
    descriptions = [
        description
        for description in PRODUCT_BINARY_SENSORS
        if supported or not description.needs_segments
    ]

    def _factory(
        coordinator: PriceBuddyCoordinator, product_id: int
    ) -> Iterable[BinarySensorEntity]:
        return (
            ProductBinarySensor(coordinator, product_id, description)
            for description in descriptions
        )

    async_setup_product_entities(entry, async_add_entities, _factory)


class ProductBinarySensor(PriceBuddyProductEntity, BinarySensorEntity):
    """A yes/no fact about one product."""

    entity_description: ProductBinarySensorDescription

    def __init__(
        self,
        coordinator: PriceBuddyCoordinator,
        product_id: int,
        description: ProductBinarySensorDescription,
    ) -> None:
        """Initialize the binary sensor."""
        super().__init__(coordinator, product_id, description.key)
        self.entity_description = description

    @property
    def is_on(self) -> bool | None:
        """Return the state."""
        return self.entity_description.is_on_fn(self.coordinator.data, self.product)
