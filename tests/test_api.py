"""Tests for the PriceBuddy API client and data model."""

from __future__ import annotations

from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession
import pytest
from pytest_homeassistant_custom_component.test_util.aiohttp import AiohttpClientMocker

from custom_components.pricebuddy.api import (
    PriceBuddyAuthError,
    PriceBuddyClient,
    PriceBuddyConnectionError,
    PriceBuddyPermissionError,
    PriceBuddyUnsupportedError,
    Product,
)

from .conftest import URL, default_products, list_body, listing, product


def test_best_listing_skips_out_of_stock() -> None:
    """The first in-stock listing sets the price, as in PriceBuddy."""
    rum = Product.from_api(default_products()[1])
    assert rum.best_listing is not None
    assert rum.best_listing.store_name == "Bottle Shop"
    assert rum.price == 52.0
    assert rum.in_stock is True


def test_all_out_of_stock_has_no_price() -> None:
    """A product with no in-stock listing has no price."""
    liqueur = Product.from_api(default_products()[2])
    assert liqueur.best_listing is None
    assert liqueur.price is None
    assert liqueur.in_stock is False
    # The currency still comes from a listing.
    assert liqueur.currency == "AUD"


def test_product_without_listings() -> None:
    """A product without listings has unknown stock and price."""
    item = Product.from_api(product(9, "New", []))
    assert item.in_stock is None
    assert item.price is None
    assert item.target_reached is None


@pytest.mark.parametrize(
    ("availability", "in_stock"),
    [
        (None, True),
        ("", True),
        ("in_stock", True),
        ("InStock", True),
        ("out_of_stock", False),
        ("pre_order", False),
    ],
)
def test_listing_stock_values(availability: str | None, in_stock: bool) -> None:
    """Only empty and in-stock values count as in stock."""
    item = Product.from_api(product(1, "X", [listing(availability=availability)]))
    assert item.listings[0].in_stock is in_stock


def test_target_reached_uses_in_stock_store_price() -> None:
    """The target compares in-stock store prices, not unit prices."""
    hard_drive, rum, _ = (Product.from_api(item) for item in default_products())
    assert hard_drive.target_reached is True  # 189 <= 200
    # The 40.0 listing is below the 45 target, but it is out of stock.
    assert rum.target_reached is False


def test_history_is_not_kept() -> None:
    """The client drops the price history, which can have hundreds of entries."""
    item = Product.from_api(default_products()[0])
    assert "history" not in item.listings[0].as_dict()


async def test_get_products_follows_pages(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker
) -> None:
    """The client reads every page of the product list."""
    first, second, third = default_products()
    aioclient_mock.get(f"{URL}/api/products?page=1", json=list_body([first, second], 1, 2))
    aioclient_mock.get(f"{URL}/api/products?page=2", json=list_body([third], 2, 2))
    client = PriceBuddyClient(async_get_clientsession(hass), URL, "token")

    products = await client.async_get_products()

    assert [item.id for item in products] == [1, 2, 3]
    assert aioclient_mock.call_count == 2
    _, url, _, headers = aioclient_mock.mock_calls[0]
    assert url.query["per_page"] == "100"
    assert headers["Authorization"] == "Bearer token"


@pytest.mark.parametrize(
    ("status", "error"),
    [
        (401, PriceBuddyAuthError),
        (403, PriceBuddyPermissionError),
        (400, PriceBuddyUnsupportedError),
        (500, PriceBuddyConnectionError),
        (302, PriceBuddyConnectionError),
    ],
)
async def test_http_errors(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, status: int, error: type[Exception]
) -> None:
    """The client maps HTTP status codes to errors."""
    aioclient_mock.get(f"{URL}/api/products", status=status)
    client = PriceBuddyClient(async_get_clientsession(hass), URL, "token")
    with pytest.raises(error):
        await client.async_get_products()


async def test_html_reply_is_a_connection_error(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker
) -> None:
    """A wrong URL that returns HTML gives a clear error."""
    aioclient_mock.get(
        f"{URL}/api/products", text="<html></html>", headers={"Content-Type": "text/html"}
    )
    client = PriceBuddyClient(async_get_clientsession(hass), URL, "token")
    with pytest.raises(PriceBuddyConnectionError):
        await client.async_get_products()


async def test_user_without_ability_returns_none(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker
) -> None:
    """A token without the account ability still works."""
    aioclient_mock.get(f"{URL}/api/user", status=403)
    client = PriceBuddyClient(async_get_clientsession(hass), URL, "token")
    assert await client.async_get_user() is None
