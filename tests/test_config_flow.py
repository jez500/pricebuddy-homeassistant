"""Tests for the PriceBuddy config flow."""

from __future__ import annotations

from homeassistant.config_entries import SOURCE_USER
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry
from pytest_homeassistant_custom_component.test_util.aiohttp import AiohttpClientMocker

from custom_components.pricebuddy.const import CONF_SCAN_INTERVAL, DOMAIN

from .conftest import TOKEN, URL, MockApi


async def test_user_flow_creates_entry(hass: HomeAssistant, mock_api: MockApi) -> None:
    """A valid URL and token create an entry."""
    mock_api()
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": SOURCE_USER})
    assert result["type"] is FlowResultType.FORM

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        {"url": f" {URL}/ ", "api_token": f" {TOKEN} ", "verify_ssl": True},
    )
    await hass.async_block_till_done()

    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == "PriceBuddy (Jez)"
    assert result["data"] == {"url": URL, "api_token": TOKEN, "verify_ssl": True}
    assert result["result"].unique_id == f"{URL}#1"


async def test_user_flow_without_account_ability(hass: HomeAssistant, mock_api: MockApi) -> None:
    """A token without the account ability uses the URL as the unique id."""
    mock_api(user_status=403)
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": SOURCE_USER})
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"url": URL, "api_token": TOKEN, "verify_ssl": True}
    )
    await hass.async_block_till_done()
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == "PriceBuddy (pricebuddy.local)"
    assert result["result"].unique_id == URL


@pytest.mark.parametrize(
    ("status", "error"),
    [(401, "invalid_auth"), (403, "missing_ability"), (500, "cannot_connect")],
)
async def test_user_flow_errors(
    hass: HomeAssistant,
    aioclient_mock: AiohttpClientMocker,
    mock_api: MockApi,
    status: int,
    error: str,
) -> None:
    """The form shows an error, and the user can try again."""
    aioclient_mock.get(f"{URL}/api/products", status=status)
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": SOURCE_USER})
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"url": URL, "api_token": TOKEN, "verify_ssl": True}
    )
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {"base": error}

    mock_api()
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"url": URL, "api_token": TOKEN, "verify_ssl": True}
    )
    await hass.async_block_till_done()
    assert result["type"] is FlowResultType.CREATE_ENTRY


async def test_user_flow_already_configured(
    hass: HomeAssistant, mock_api: MockApi, config_entry: MockConfigEntry
) -> None:
    """The same account cannot be added twice."""
    config_entry.add_to_hass(hass)
    mock_api()
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": SOURCE_USER})
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"url": URL, "api_token": TOKEN, "verify_ssl": True}
    )
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "already_configured"


async def test_reauth_flow(
    hass: HomeAssistant, mock_api: MockApi, config_entry: MockConfigEntry
) -> None:
    """A new token replaces the old token."""
    mock_api()
    config_entry.add_to_hass(hass)
    await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()

    result = await config_entry.start_reauth_flow(hass)
    assert result["step_id"] == "reauth_confirm"
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"api_token": "2|new"}
    )
    await hass.async_block_till_done()

    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "reauth_successful"
    assert config_entry.data["api_token"] == "2|new"


async def test_options_flow(
    hass: HomeAssistant, mock_api: MockApi, config_entry: MockConfigEntry
) -> None:
    """The user can change the poll interval."""
    mock_api()
    config_entry.add_to_hass(hass)
    await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()

    result = await hass.config_entries.options.async_init(config_entry.entry_id)
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {CONF_SCAN_INTERVAL: 30}
    )
    await hass.async_block_till_done()

    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert config_entry.options == {CONF_SCAN_INTERVAL: 30}
    assert config_entry.runtime_data.update_interval.total_seconds() == 30 * 60
