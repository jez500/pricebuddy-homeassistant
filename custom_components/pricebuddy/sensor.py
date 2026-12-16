"""Sensors for PriceBuddy."""

from __future__ import annotations

from collections.abc import Callable, Iterable
from dataclasses import dataclass
from datetime import datetime
from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.util import dt as dt_util

from .api import Product
from .const import (
    DOMAIN,
    MAX_LISTED_DEALS,
    SEGMENT_ATTENTION,
    SEGMENT_GOOD,
    SEGMENT_LOWEST,
    TRENDS,
)
from .coordinator import PriceBuddyConfigEntry, PriceBuddyCoordinator, PriceBuddyData
from .entity import PriceBuddyHubEntity, PriceBuddyProductEntity, async_setup_product_entities

PARALLEL_UPDATES = 0


@dataclass(frozen=True, kw_only=True)
class HubSensorDescription(SensorEntityDescription):
    """Describe a sensor of the PriceBuddy instance."""

    products_fn: Callable[[PriceBuddyData], list[Product]]
    needs_segments: bool = True


HUB_SENSORS: tuple[HubSensorDescription, ...] = (
    HubSensorDescription(
        key="products",
        state_class=SensorStateClass.MEASUREMENT,
        products_fn=lambda data: sorted(data.products.values(), key=lambda p: p.title.lower()),
        needs_segments=False,
    ),
    HubSensorDescription(
        key="good_deals",
        state_class=SensorStateClass.MEASUREMENT,
        products_fn=lambda data: data.segment_products(SEGMENT_GOOD),
    ),
    HubSensorDescription(
        key="lowest_prices",
        state_class=SensorStateClass.MEASUREMENT,
        products_fn=lambda data: data.segment_products(SEGMENT_LOWEST),
    ),
    HubSensorDescription(
        key="targets_reached",
        state_class=SensorStateClass.MEASUREMENT,
        products_fn=lambda data: sorted(
            (p for p in data.products.values() if p.target_reached),
            key=lambda p: p.title.lower(),
        ),
        needs_segments=False,
    ),
    HubSensorDescription(
        key="needs_attention",
        state_class=SensorStateClass.MEASUREMENT,
        products_fn=lambda data: data.segment_products(SEGMENT_ATTENTION),
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: PriceBuddyConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up PriceBuddy sensors."""
    coordinator = entry.runtime_data
    supported = coordinator.data.segments_supported
    # Add the product sensors first. The hub sensors list the entity id of
    # each product price sensor, so those ids must exist in the registry.
    async_setup_product_entities(entry, async_add_entities, _product_sensors)
    async_add_entities(
        PriceBuddyHubSensor(coordinator, description)
        for description in HUB_SENSORS
        if supported or not description.needs_segments
    )


def _product_sensors(coordinator: PriceBuddyCoordinator, product_id: int) -> Iterable[SensorEntity]:
    """Return the sensors of one product."""
    return (
        ProductPriceSensor(coordinator, product_id),
        ProductStoreSensor(coordinator, product_id),
        ProductTrendSensor(coordinator, product_id),
        ProductLastUpdateSensor(coordinator, product_id),
    )


class PriceBuddyHubSensor(PriceBuddyHubEntity, SensorEntity):
    """A count of products, with the products listed in the attributes."""

    entity_description: HubSensorDescription

    def __init__(
        self, coordinator: PriceBuddyCoordinator, description: HubSensorDescription
    ) -> None:
        """Initialize the sensor."""
        super().__init__(coordinator, description.key)
        self.entity_description = description

    @property
    def native_value(self) -> int:
        """Return the number of products."""
        return len(self.entity_description.products_fn(self.coordinator.data))

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        """Return a short list of the products."""
        if self.entity_description.key == "products":
            return None
        products = self.entity_description.products_fn(self.coordinator.data)
        client = self.coordinator.client
        entity_registry = er.async_get(self.hass)
        entry_id = self.coordinator.config_entry.entry_id
        listed = []
        for product in products[:MAX_LISTED_DEALS]:
            best = product.best_listing
            listed.append(
                {
                    "id": product.id,
                    "title": product.title,
                    "price": product.price,
                    "currency": product.currency,
                    "target_price": product.notify_price,
                    "store": best.store_name if best else None,
                    "url": best.url if best else None,
                    "product_url": client.product_url(product.id),
                    "image": product.image,
                    "trend": product.trend,
                    # The price sensor, so a card can open its history.
                    "entity_id": entity_registry.async_get_entity_id(
                        "sensor", DOMAIN, f"{entry_id}_product_{product.id}_price"
                    ),
                }
            )
        return {"products": listed, "truncated": len(products) > MAX_LISTED_DEALS}


class ProductPriceSensor(PriceBuddyProductEntity, SensorEntity):
    """The price at the cheapest in-stock store."""

    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_suggested_display_precision = 2

    def __init__(self, coordinator: PriceBuddyCoordinator, product_id: int) -> None:
        """Initialize the sensor."""
        super().__init__(coordinator, product_id, "price")

    @property
    def native_value(self) -> float | None:
        """Return the price."""
        return self.product.price

    @property
    def native_unit_of_measurement(self) -> str | None:
        """Return the currency code as the unit."""
        return self.product.currency

    @property
    def entity_picture(self) -> str | None:
        """Return the product image."""
        return self.product.image

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Return details of the product and of each store listing."""
        product = self.product
        best = product.best_listing
        return {
            "product_id": product.id,
            "store": best.store_name if best else None,
            "url": best.url if best else None,
            "unit_price": product.unit_price,
            "unit_of_measure": product.unit_of_measure,
            "target_price": product.notify_price,
            "target_percent": product.notify_percent,
            "in_stock": product.in_stock,
            "paused": product.paused,
            "favourite": product.favourite,
            "product_url": self.coordinator.client.product_url(product.id),
            "title": product.title,
            "store_count": len(product.listings),
            **self._insight_attributes(),
            "listings": [listing.as_dict() for listing in product.listings],
        }

    def _insight_attributes(self) -> dict[str, Any]:
        """Return PriceBuddy's statistics and verdict, when the integration has them."""
        insights = self.coordinator.data.insights.get(self.product_id)
        if insights is None:
            return {}
        return {
            "lowest_price": insights.lowest,
            "average_price": insights.average,
            "highest_price": insights.highest,
            "percent_vs_average": insights.percent_vs_average,
            "verdict": insights.verdict_key,
            "verdict_text": insights.verdict,
            "deal_score": insights.deal_score,
            "all_time_low": insights.is_all_time_low,
            "low_confidence": insights.low_confidence,
            "percent_cheaper_than": insights.percent_cheaper_than,
        }


class ProductStoreSensor(PriceBuddyProductEntity, SensorEntity):
    """The store with the cheapest in-stock listing."""

    def __init__(self, coordinator: PriceBuddyCoordinator, product_id: int) -> None:
        """Initialize the sensor."""
        super().__init__(coordinator, product_id, "best_store")

    @property
    def native_value(self) -> str | None:
        """Return the store name."""
        best = self.product.best_listing
        return best.store_name if best else None


class ProductTrendSensor(PriceBuddyProductEntity, SensorEntity):
    """The price trend of the best listing."""

    _attr_device_class = SensorDeviceClass.ENUM
    _attr_options = TRENDS

    def __init__(self, coordinator: PriceBuddyCoordinator, product_id: int) -> None:
        """Initialize the sensor."""
        super().__init__(coordinator, product_id, "trend")

    @property
    def native_value(self) -> str | None:
        """Return the trend: up, down, lowest or none."""
        trend = self.product.trend
        return trend if trend in TRENDS else None


class ProductLastUpdateSensor(PriceBuddyProductEntity, SensorEntity):
    """When PriceBuddy last saved the product. A price check saves it.

    This is a separate sensor and not an attribute of the price sensor. It
    changes on each check, and a changed attribute makes the recorder store
    every attribute of the price sensor again.
    """

    _attr_device_class = SensorDeviceClass.TIMESTAMP
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(self, coordinator: PriceBuddyCoordinator, product_id: int) -> None:
        """Initialize the sensor."""
        super().__init__(coordinator, product_id, "last_update")

    @property
    def native_value(self) -> datetime | None:
        """Return the time of the last update."""
        value = self.product.updated_at
        return dt_util.parse_datetime(value) if value else None
