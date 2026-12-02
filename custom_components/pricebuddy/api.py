"""Async client for the PriceBuddy REST API."""

from __future__ import annotations

import asyncio
from dataclasses import dataclass, field
import logging
from typing import Any

import aiohttp

from .const import IN_STOCK_VALUES

_LOGGER = logging.getLogger(__name__)

REQUEST_TIMEOUT = 30
PER_PAGE = 100
# A guard against a server that never reports the last page.
MAX_PAGES = 100


class PriceBuddyError(Exception):
    """Base error for the PriceBuddy client."""


class PriceBuddyConnectionError(PriceBuddyError):
    """The client cannot reach PriceBuddy, or PriceBuddy sent a bad reply."""


class PriceBuddyAuthError(PriceBuddyError):
    """PriceBuddy rejected the API token (401)."""


class PriceBuddyPermissionError(PriceBuddyError):
    """The API token does not have the ability that the request needs (403)."""


class PriceBuddyUnsupportedError(PriceBuddyError):
    """PriceBuddy does not support the request, for example an old version."""


@dataclass(slots=True)
class Listing:
    """One store listing of a product (one `price_cache` entry)."""

    store_name: str | None
    url: str | None
    price: float | None
    unit_price: float | None
    currency: str | None
    trend: str | None
    availability: str | None
    variant: str | None
    last_checked: str | None
    check_failed: bool

    @property
    def in_stock(self) -> bool:
        """Return True when PriceBuddy counts this listing as in stock."""
        return self.availability in IN_STOCK_VALUES

    @classmethod
    def from_api(cls, data: dict[str, Any]) -> Listing:
        """Create a listing from a `price_cache` entry."""
        return cls(
            store_name=data.get("store_name"),
            url=data.get("url"),
            price=_to_float(data.get("price")),
            unit_price=_to_float(data.get("unit_price")),
            currency=data.get("currency"),
            trend=data.get("trend"),
            availability=data.get("availability"),
            variant=data.get("variant"),
            last_checked=data.get("last_checked") or data.get("last_scrape"),
            check_failed=bool(data.get("check_failed")),
        )

    def as_dict(self) -> dict[str, Any]:
        """Return the listing as a dict for state attributes."""
        return {
            "store": self.store_name,
            "price": self.price,
            "unit_price": self.unit_price,
            "currency": self.currency,
            "trend": self.trend,
            "in_stock": self.in_stock,
            "availability": self.availability,
            "variant": self.variant,
            "url": self.url,
            # Leave out last_checked. It changes on each check, and each change
            # makes the recorder write a new attributes row.
            "check_failed": self.check_failed,
        }


@dataclass(slots=True)
class Product:
    """A product that PriceBuddy tracks."""

    id: int
    title: str
    image: str | None
    status: str | None
    paused: bool
    favourite: bool
    notify_price: float | None
    notify_percent: float | None
    unit_of_measure: str | None
    # When PriceBuddy last saved the product, in UTC. A price check saves it.
    updated_at: str | None = None
    listings: list[Listing] = field(default_factory=list)

    @property
    def best_listing(self) -> Listing | None:
        """Return the listing that sets the product price.

        PriceBuddy sorts `price_cache` by unit price and uses the first
        in-stock entry as the product price. This property does the same.
        """
        return next((item for item in self.listings if item.in_stock), None)

    @property
    def price(self) -> float | None:
        """Return the price at the best in-stock store."""
        best = self.best_listing
        return best.price if best else None

    @property
    def unit_price(self) -> float | None:
        """Return the unit price at the best in-stock store."""
        best = self.best_listing
        return best.unit_price if best else None

    @property
    def currency(self) -> str | None:
        """Return the currency of the product price."""
        best = self.best_listing
        if best and best.currency:
            return best.currency
        return next((item.currency for item in self.listings if item.currency), None)

    @property
    def trend(self) -> str | None:
        """Return the trend of the best listing, or of the first listing."""
        listing = self.best_listing or (self.listings[0] if self.listings else None)
        return listing.trend if listing else None

    @property
    def in_stock(self) -> bool | None:
        """Return True when one listing is in stock. Return None without listings."""
        if not self.listings:
            return None
        return any(item.in_stock for item in self.listings)

    @property
    def target_reached(self) -> bool | None:
        """Return True when an in-stock price is at or below the target price.

        PriceBuddy compares the price that the store charges, not the unit
        price, with the target. Return None when the product has no target.
        """
        if self.notify_price is None:
            return None
        return any(
            item.in_stock and item.price is not None and 0 < item.price <= self.notify_price
            for item in self.listings
        )

    @classmethod
    def from_api(cls, data: dict[str, Any]) -> Product:
        """Create a product from an API product object."""
        return cls(
            id=int(data["id"]),
            title=str(data.get("title") or f"Product {data['id']}"),
            image=data.get("image") or None,
            status=data.get("status"),
            paused=bool(data.get("paused")),
            favourite=bool(data.get("favourite")),
            notify_price=_to_float(data.get("notify_price")),
            notify_percent=_to_float(data.get("notify_percent")),
            unit_of_measure=data.get("unit_of_measure"),
            updated_at=data.get("updated_at"),
            listings=[
                Listing.from_api(item)
                for item in data.get("price_cache") or []
                if isinstance(item, dict)
            ],
        )


@dataclass(slots=True)
class Insights:
    """The price statistics and the deal verdict that PriceBuddy calculates."""

    lowest: float | None
    highest: float | None
    average: float | None
    percent_vs_average: float | None
    verdict_key: str | None
    verdict: str | None
    deal_score: float | None
    is_all_time_low: bool
    low_confidence: bool
    has_enough_data: bool
    percent_cheaper_than: int | None

    @classmethod
    def from_api(cls, data: dict[str, Any]) -> Insights:
        """Create insights from the `insights` block of a product."""
        stats = data.get("stats") or {}
        deal = data.get("dealScore") or {}
        percentile = data.get("percentile") or {}
        cheaper = percentile.get("percentCheaperThan")
        return cls(
            lowest=_to_float(stats.get("lowest")),
            highest=_to_float(stats.get("highest")),
            average=_to_float(stats.get("average")),
            percent_vs_average=_to_float(stats.get("percentVsAverage")),
            verdict_key=deal.get("verdictKey"),
            verdict=deal.get("verdict"),
            deal_score=_to_float(deal.get("score")),
            is_all_time_low=bool(deal.get("isAllTimeLow")),
            low_confidence=bool(deal.get("lowConfidence")),
            has_enough_data=bool(data.get("hasEnoughData")),
            percent_cheaper_than=int(cheaper) if isinstance(cheaper, (int, float)) else None,
        )


def _to_float(value: Any) -> float | None:
    """Convert an API number to a float. Return None for an empty value."""
    if value is None or value == "":
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


class PriceBuddyClient:
    """Client for the PriceBuddy REST API."""

    def __init__(self, session: aiohttp.ClientSession, url: str, token: str) -> None:
        """Initialize the client."""
        self._session = session
        self._base_url = url.rstrip("/")
        self._token = token

    @property
    def base_url(self) -> str:
        """Return the base URL of the PriceBuddy instance."""
        return self._base_url

    def product_url(self, product_id: int) -> str:
        """Return the URL of a product page in the PriceBuddy web interface."""
        return f"{self._base_url}/admin/products/{product_id}"

    async def _request(self, path: str, params: dict[str, Any] | None = None) -> Any:
        """Send a GET request and return the decoded JSON body."""
        headers = {
            "Authorization": f"Bearer {self._token}",
            "Accept": "application/json",
        }
        try:
            async with asyncio.timeout(REQUEST_TIMEOUT):
                response = await self._session.get(
                    f"{self._base_url}/api{path}",
                    headers=headers,
                    params=params,
                    allow_redirects=False,
                )
                async with response:
                    if response.status == 401:
                        raise PriceBuddyAuthError("PriceBuddy rejected the API token")
                    if response.status == 403:
                        raise PriceBuddyPermissionError(
                            f"The API token cannot access {path}"
                        )
                    if response.status in (400, 404, 422):
                        raise PriceBuddyUnsupportedError(
                            f"PriceBuddy does not support {path} ({response.status})"
                        )
                    if response.status != 200:
                        raise PriceBuddyConnectionError(
                            f"PriceBuddy returned HTTP {response.status} for {path}"
                        )
                    try:
                        return await response.json()
                    except (aiohttp.ContentTypeError, ValueError) as err:
                        raise PriceBuddyConnectionError(
                            "PriceBuddy did not return JSON. Check the URL."
                        ) from err
        except TimeoutError as err:
            raise PriceBuddyConnectionError("PriceBuddy did not reply in time") from err
        except aiohttp.ClientError as err:
            raise PriceBuddyConnectionError(f"Cannot connect to PriceBuddy: {err}") from err

    async def _paginate(self, path: str, params: dict[str, Any]) -> list[dict[str, Any]]:
        """Return the items of every page of a paginated list endpoint."""
        items: list[dict[str, Any]] = []
        page = 1
        while page <= MAX_PAGES:
            body = await self._request(path, {**params, "per_page": PER_PAGE, "page": page})
            if not isinstance(body, dict) or not isinstance(body.get("data"), list):
                raise PriceBuddyConnectionError("PriceBuddy returned an unexpected list")
            items.extend(item for item in body["data"] if isinstance(item, dict))
            last_page = (body.get("meta") or {}).get("last_page") or 1
            if page >= int(last_page):
                break
            page += 1
        return items

    async def async_get_user(self) -> dict[str, Any] | None:
        """Return the account of the token. Return None when the token cannot read it."""
        try:
            body = await self._request("/user")
        except (PriceBuddyPermissionError, PriceBuddyUnsupportedError):
            return None
        return body if isinstance(body, dict) else None

    async def async_validate(self) -> None:
        """Check that the token can list products. Raise an error if it cannot."""
        await self._request("/products", {"per_page": 1, "fields[products]": "id"})

    async def async_get_products(self) -> list[Product]:
        """Return every product of the account."""
        items = await self._paginate("/products", {"sort": "id"})
        products: list[Product] = []
        for item in items:
            try:
                products.append(Product.from_api(item))
            except (KeyError, TypeError, ValueError):
                _LOGGER.debug("Skipping a product that has no valid id: %s", item)
        return products

    async def async_get_insights(self, product_id: int) -> Insights | None:
        """Return the insights of one product. Return None when there are none.

        The request needs the `product:detail` ability.
        """
        body = await self._request(f"/products/{product_id}", {"include": "insights"})
        data = body.get("data") if isinstance(body, dict) else None
        insights = data.get("insights") if isinstance(data, dict) else None
        return Insights.from_api(insights) if isinstance(insights, dict) else None

    async def async_get_segment_ids(self, segment: str) -> set[int]:
        """Return the ids of the products in one products-list tab."""
        items = await self._paginate(
            "/products",
            {"filter[segment]": segment, "fields[products]": "id"},
        )
        return {int(item["id"]) for item in items if "id" in item}
