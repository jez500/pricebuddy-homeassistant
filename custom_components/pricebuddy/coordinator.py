"""Data update coordinator for PriceBuddy."""

from __future__ import annotations

import asyncio
from dataclasses import dataclass, field
from datetime import timedelta
import logging

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import (
    Insights,
    PriceBuddyAuthError,
    PriceBuddyClient,
    PriceBuddyError,
    PriceBuddyPermissionError,
    PriceBuddyUnsupportedError,
    Product,
)
from .const import (
    DOMAIN,
    EVENT_NEW_DEAL,
    EVENT_PRICE_DROP,
    SEGMENT_GOOD,
    SEGMENT_LOWEST,
    SEGMENTS,
)

_LOGGER = logging.getLogger(__name__)

type PriceBuddyConfigEntry = ConfigEntry[PriceBuddyCoordinator]


@dataclass(slots=True)
class PriceBuddyData:
    """The data of one poll."""

    products: dict[int, Product] = field(default_factory=dict)
    segments: dict[str, set[int]] = field(default_factory=dict)
    # False when the PriceBuddy version does not support `filter[segment]`.
    segments_supported: bool = True
    # PriceBuddy's statistics and verdict of each product, when the token can read them.
    insights: dict[int, Insights] = field(default_factory=dict)

    def in_segment(self, segment: str, product_id: int) -> bool:
        """Return True when the product is in the products-list tab."""
        return product_id in self.segments.get(segment, set())

    def segment_products(self, segment: str) -> list[Product]:
        """Return the products of a tab, sorted by title."""
        ids = self.segments.get(segment, set())
        return sorted(
            (product for pid, product in self.products.items() if pid in ids),
            key=lambda product: product.title.lower(),
        )


class PriceBuddyCoordinator(DataUpdateCoordinator[PriceBuddyData]):
    """Poll PriceBuddy for products and deal segments."""

    config_entry: PriceBuddyConfigEntry

    def __init__(
        self,
        hass: HomeAssistant,
        entry: PriceBuddyConfigEntry,
        client: PriceBuddyClient,
        update_interval: timedelta,
    ) -> None:
        """Initialize the coordinator."""
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=DOMAIN,
            update_interval=update_interval,
        )
        self.client = client
        # The device registry id of the instance device. Setup sets it.
        self.hub_device_id: str | None = None
        # The insights of each product, with the updated_at they belong to.
        # None means that PriceBuddy has no insights for the product yet.
        self._insights: dict[int, tuple[str | None, Insights | None]] = {}
        # False when the token cannot read product details (no product:detail).
        self.insights_supported = True

    async def _async_update_data(self) -> PriceBuddyData:
        """Read products and segments from PriceBuddy."""
        try:
            products = await self.client.async_get_products()
            segments, supported = await self._async_get_segments()
            await self._async_update_insights(products)
        except PriceBuddyAuthError as err:
            raise ConfigEntryAuthFailed(str(err)) from err
        except PriceBuddyPermissionError as err:
            # A token without the product list ability can never work. Ask the
            # user for a new token instead of retrying forever.
            raise ConfigEntryAuthFailed(str(err)) from err
        except PriceBuddyError as err:
            raise UpdateFailed(str(err)) from err

        data = PriceBuddyData(
            products={product.id: product for product in products},
            segments=segments,
            segments_supported=supported,
            insights={
                pid: insights
                for pid, (_, insights) in self._insights.items()
                if insights is not None
            },
        )

        if self.data is not None:
            self._fire_events(self.data, data)

        return data

    async def _async_update_insights(self, products: list[Product]) -> None:
        """Read the insights of each product that changed since the last read.

        A price check saves the product, which changes its updated_at. The
        insights cannot change without that, so an unchanged product keeps
        its cached insights and costs no request.
        """
        current = {product.id for product in products}
        for product_id in list(self._insights):
            if product_id not in current:
                del self._insights[product_id]

        if not self.insights_supported:
            return

        stale = [
            product
            for product in products
            if product.id not in self._insights
            or self._insights[product.id][0] != product.updated_at
        ]
        if not stale:
            return

        semaphore = asyncio.Semaphore(4)

        async def _fetch(product: Product) -> None:
            async with semaphore:
                try:
                    insights = await self.client.async_get_insights(product.id)
                except (PriceBuddyAuthError, PriceBuddyPermissionError):
                    raise
                except PriceBuddyError as err:
                    # Keep the old insights. The next poll tries again.
                    _LOGGER.debug("Cannot read the insights of product %s: %s", product.id, err)
                    return
            self._insights[product.id] = (product.updated_at, insights)

        try:
            await asyncio.gather(*(_fetch(product) for product in stale))
        except PriceBuddyPermissionError:
            # The token can list products but cannot read one product. The
            # integration works without the price statistics and verdicts.
            self.insights_supported = False
            self._insights.clear()
            _LOGGER.warning(
                "The PriceBuddy API token cannot read product details, so prices have "
                "no statistics or verdict. Give the token the product:detail ability "
                "and reload the integration to add them"
            )

    async def _async_get_segments(self) -> tuple[dict[str, set[int]], bool]:
        """Read the product ids of each tab.

        PriceBuddy versions before the segment filter reply 400. The
        integration then works without the deal entities.
        """
        segments: dict[str, set[int]] = {}
        for segment in SEGMENTS:
            try:
                segments[segment] = await self.client.async_get_segment_ids(segment)
            except PriceBuddyUnsupportedError:
                _LOGGER.debug("PriceBuddy does not support the %s segment", segment)
                return {}, False
        return segments, True

    def _fire_events(self, old: PriceBuddyData, new: PriceBuddyData) -> None:
        """Fire events for price drops and for products that became deals."""
        entry_id = self.config_entry.entry_id

        for product_id, product in new.products.items():
            previous = old.products.get(product_id)
            if previous is None:
                continue

            best = product.best_listing
            base = {
                "config_entry_id": entry_id,
                "product_id": product_id,
                "title": product.title,
                "price": product.price,
                "currency": product.currency,
                "store": best.store_name if best else None,
                "url": best.url if best else None,
                "product_url": self.client.product_url(product_id),
                "image": product.image,
            }

            if (
                previous.price is not None
                and product.price is not None
                and product.price < previous.price
            ):
                self.hass.bus.async_fire(
                    EVENT_PRICE_DROP,
                    {
                        **base,
                        "previous_price": previous.price,
                        "drop": round(previous.price - product.price, 2),
                        "drop_percent": round(
                            (previous.price - product.price) / previous.price * 100, 1
                        ),
                    },
                )

            if not old.segments_supported:
                continue

            for segment in (SEGMENT_GOOD, SEGMENT_LOWEST):
                if new.in_segment(segment, product_id) and not old.in_segment(
                    segment, product_id
                ):
                    self.hass.bus.async_fire(EVENT_NEW_DEAL, {**base, "deal": segment})
