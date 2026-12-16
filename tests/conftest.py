"""Fixtures for PriceBuddy tests."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any
from unittest.mock import AsyncMock, MagicMock

from homeassistant.components.frontend import DATA_EXTRA_MODULE_URL
from homeassistant.core import HomeAssistant
import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry
from pytest_homeassistant_custom_component.test_util.aiohttp import AiohttpClientMocker

from custom_components.pricebuddy.const import DOMAIN

URL = "http://pricebuddy.local"
TOKEN = "1|secret-token"


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations: None) -> None:
    """Let Home Assistant load the integration from custom_components."""


@pytest.fixture(autouse=True)
def mock_frontend(hass: HomeAssistant) -> MagicMock:
    """Mark http and frontend as loaded, and give hass a mock HTTP server.

    The test environment does not have the frontend files, so the real
    frontend integration cannot start.
    """
    hass.config.components.update({"http", "frontend"})
    hass.http = MagicMock()
    hass.http.async_register_static_paths = AsyncMock()
    hass.data[DATA_EXTRA_MODULE_URL] = set()
    return hass.http


def listing(**overrides: Any) -> dict[str, Any]:
    """Return a price_cache entry in the shape that the API sends."""
    entry = {
        "store_id": 1,
        "store_name": "Store A",
        "url_id": 10,
        "url": "https://store-a.example/item",
        "trend": "down",
        "price": 100.0,
        "unit_price": 100.0,
        "price_factor": 1,
        "history": {"2026-12-01": 110.0, "2026-12-02": 100.0},
        "last_scrape": "2026-12-02 06:01:43",
        "last_checked": "2026-12-02 06:01:43",
        "check_failed": False,
        "check_reason": None,
        "locale": "en_AU",
        "currency": "AUD",
        "unit_of_measure": None,
        "availability": None,
        "variant": None,
        "price_breakdown": None,
    }
    entry.update(overrides)
    return entry


def product(
    product_id: int, title: str, price_cache: list[dict[str, Any]], **overrides: Any
) -> dict[str, Any]:
    """Return a product in the shape that the API sends."""
    data = {
        "id": product_id,
        "title": title,
        "unit_of_measure": None,
        "image": f"https://img.example/{product_id}.jpg",
        "notes": None,
        "status": "p",
        "weight": 1,
        "current_price": price_cache[0]["unit_price"] if price_cache else 0,
        "notify_price": None,
        "notify_percent": None,
        "ignore_price_below": None,
        "ignore_price_above": None,
        "notify_in_stock": False,
        "notify_on_change": False,
        "refresh_interval": None,
        "next_check_at": None,
        "paused": False,
        "favourite": True,
        "only_official": 0,
        "price_cache": price_cache,
        "ignored_urls": None,
        "user_id": 1,
        "created_at": "2025-02-08T20:27:29.000000Z",
        "updated_at": "2026-12-01T19:00:30.000000Z",
    }
    data.update(overrides)
    return data


def default_products() -> list[dict[str, Any]]:
    """Return three products that cover the main cases."""
    return [
        # In stock at two stores. Store B is cheaper by unit price, so it is first.
        product(
            1,
            "Hard Drive",
            [
                listing(
                    store_name="Store B",
                    url="https://b.example/hd",
                    price=189.0,
                    unit_price=189.0,
                    trend="lowest",
                ),
                listing(
                    store_name="Store A",
                    url="https://a.example/hd",
                    price=250.0,
                    unit_price=250.0,
                    trend="up",
                ),
            ],
            notify_price=200,
        ),
        # The cheapest store is out of stock. The second store sets the price.
        product(
            2,
            "Rum 1L",
            [
                listing(
                    store_name="Cheap Liquor",
                    price=40.0,
                    unit_price=40.0,
                    availability="out_of_stock",
                ),
                listing(store_name="Bottle Shop", price=52.0, unit_price=52.0, trend="down"),
            ],
            notify_price=45,
        ),
        # Every store is out of stock.
        product(
            3,
            "Liqueur",
            [
                listing(
                    store_name="Dan",
                    price=20.0,
                    unit_price=20.0,
                    availability="out_of_stock",
                    trend="none",
                )
            ],
        ),
    ]


def hard_drive_insights() -> dict[str, Any]:
    """Return an insights block in the shape that the API sends."""
    return {
        "dailyBest": {"2026-12-01": 200.0, "2026-12-02": 189.0},
        "bestPrice": 189.0,
        "bestStore": "Store B",
        "stats": {
            "lowest": 189.0,
            "lowestDate": "2026-12-02",
            "lowestStore": "Store B",
            "highest": 320.0,
            "highestDate": "2026-04-18",
            "average": 251.5,
            "current": 189.0,
            "percentVsAverage": -25,
        },
        "percentile": {"beatFraction": 1.0, "percentCheaperThan": 100},
        "dealScore": {
            "score": 9.5,
            "verdictKey": "great",
            "verdict": "Great time to buy",
            "isAllTimeLow": True,
            "lowConfidence": False,
        },
        "hasEnoughData": True,
    }


def list_body(items: list[dict[str, Any]], page: int = 1, last_page: int = 1) -> dict[str, Any]:
    """Wrap items in a paginated list response."""
    return {
        "data": items,
        "links": {},
        "meta": {
            "current_page": page,
            "last_page": last_page,
            "per_page": 100,
            "total": len(items),
        },
    }


MockApi = Callable[..., None]


@pytest.fixture
def mock_api(aioclient_mock: AiohttpClientMocker) -> MockApi:
    """Return a function that registers the API responses.

    The mocker uses the first registered URL whose query is a subset of the
    request query. Register the segment URLs before the plain product list.
    """

    def _register(
        products: list[dict[str, Any]] | None = None,
        segments: dict[str, list[int]] | None = None,
        segments_status: int = 200,
        user: dict[str, Any] | None = None,
        user_status: int = 200,
        insights: dict[int, dict[str, Any]] | None = None,
        insights_status: int = 200,
    ) -> None:
        aioclient_mock.clear_requests()
        products = default_products() if products is None else products
        segments = (
            {"good": [1], "lowest": [1], "alerts": [1, 2], "attention": []}
            if segments is None
            else segments
        )
        for name in ("good", "lowest", "alerts", "attention"):
            aioclient_mock.get(
                f"{URL}/api/products?filter[segment]={name}",
                status=segments_status,
                json=list_body([{"id": pid} for pid in segments.get(name, [])])
                if segments_status == 200
                else {"message": "bad"},
            )
        insights = {1: hard_drive_insights()} if insights is None else insights
        for item in products:
            pid = item["id"]
            body = {"data": {**item, "insights": insights[pid]} if pid in insights else item}
            aioclient_mock.get(
                f"{URL}/api/products/{pid}",
                status=insights_status,
                json=body if insights_status == 200 else {"message": "denied"},
            )
        aioclient_mock.get(f"{URL}/api/products", json=list_body(products))
        aioclient_mock.get(
            f"{URL}/api/user",
            status=user_status,
            json=user if user is not None else {"id": 1, "name": "Jez", "email": "a@b.c"},
        )

    return _register


@pytest.fixture
def config_entry() -> MockConfigEntry:
    """Return a config entry for PriceBuddy."""
    return MockConfigEntry(
        domain=DOMAIN,
        title="PriceBuddy (Jez)",
        unique_id=f"{URL}#1",
        data={"url": URL, "api_token": TOKEN, "verify_ssl": True},
    )
