"""Config flow for PriceBuddy."""

from __future__ import annotations

from collections.abc import Mapping
import logging
from typing import Any
from urllib.parse import urlparse

from homeassistant.config_entries import (
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlowWithReload,
)
from homeassistant.const import CONF_API_TOKEN, CONF_URL, CONF_VERIFY_SSL
from homeassistant.core import callback
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.selector import (
    NumberSelector,
    NumberSelectorConfig,
    NumberSelectorMode,
    TextSelector,
    TextSelectorConfig,
    TextSelectorType,
)
import voluptuous as vol

from .api import (
    PriceBuddyAuthError,
    PriceBuddyClient,
    PriceBuddyConnectionError,
    PriceBuddyError,
    PriceBuddyPermissionError,
)
from .const import (
    CONF_SCAN_INTERVAL,
    DEFAULT_SCAN_INTERVAL_MINUTES,
    DOMAIN,
    MAX_SCAN_INTERVAL_MINUTES,
    MIN_SCAN_INTERVAL_MINUTES,
)

_LOGGER = logging.getLogger(__name__)

TOKEN_SELECTOR = TextSelector(TextSelectorConfig(type=TextSelectorType.PASSWORD))

USER_SCHEMA = vol.Schema(
    {
        vol.Required(CONF_URL): TextSelector(TextSelectorConfig(type=TextSelectorType.URL)),
        vol.Required(CONF_API_TOKEN): TOKEN_SELECTOR,
        vol.Required(CONF_VERIFY_SSL, default=True): bool,
    }
)


def _normalize_url(url: str) -> str:
    """Return the URL without spaces or a trailing slash, and with a scheme."""
    url = url.strip().rstrip("/")
    if "://" not in url:
        url = f"http://{url}"
    return url


async def _async_validate(
    flow: ConfigFlow, url: str, token: str, verify_ssl: bool
) -> tuple[dict[str, Any] | None, str | None]:
    """Check the URL and the token. Return the account and an error key."""
    session = async_get_clientsession(flow.hass, verify_ssl=verify_ssl)
    client = PriceBuddyClient(session, url, token)
    try:
        await client.async_validate()
        user = await client.async_get_user()
    except PriceBuddyAuthError:
        return None, "invalid_auth"
    except PriceBuddyPermissionError:
        return None, "missing_ability"
    except PriceBuddyConnectionError:
        return None, "cannot_connect"
    except PriceBuddyError:
        return None, "cannot_connect"
    except Exception:
        _LOGGER.exception("Unexpected error while connecting to PriceBuddy")
        return None, "unknown"
    return user or {}, None


class PriceBuddyConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle a config flow for PriceBuddy."""

    VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Ask for the PriceBuddy URL and an API token."""
        errors: dict[str, str] = {}
        if user_input is not None:
            url = _normalize_url(user_input[CONF_URL])
            token = user_input[CONF_API_TOKEN].strip()
            if not urlparse(url).hostname:
                errors[CONF_URL] = "invalid_url"
            else:
                user, error = await _async_validate(
                    self, url, token, user_input[CONF_VERIFY_SSL]
                )
                if error:
                    errors["base"] = error
                else:
                    assert user is not None
                    user_id = user.get("id")
                    await self.async_set_unique_id(
                        f"{url.lower()}#{user_id}" if user_id else url.lower()
                    )
                    self._abort_if_unique_id_configured()
                    host = urlparse(url).hostname
                    title = f"PriceBuddy ({user['name']})" if user.get("name") else f"PriceBuddy ({host})"
                    return self.async_create_entry(
                        title=title,
                        data={
                            CONF_URL: url,
                            CONF_API_TOKEN: token,
                            CONF_VERIFY_SSL: user_input[CONF_VERIFY_SSL],
                        },
                    )

        return self.async_show_form(
            step_id="user",
            data_schema=self.add_suggested_values_to_schema(USER_SCHEMA, user_input),
            errors=errors,
        )

    async def async_step_reauth(
        self, entry_data: Mapping[str, Any]
    ) -> ConfigFlowResult:
        """Start re-authentication after PriceBuddy rejects the token."""
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Ask for a new API token."""
        entry = self._get_reauth_entry()
        errors: dict[str, str] = {}
        if user_input is not None:
            token = user_input[CONF_API_TOKEN].strip()
            _, error = await _async_validate(
                self, entry.data[CONF_URL], token, entry.data.get(CONF_VERIFY_SSL, True)
            )
            if error:
                errors["base"] = error
            else:
                return self.async_update_reload_and_abort(
                    entry, data_updates={CONF_API_TOKEN: token}
                )

        return self.async_show_form(
            step_id="reauth_confirm",
            data_schema=vol.Schema({vol.Required(CONF_API_TOKEN): TOKEN_SELECTOR}),
            description_placeholders={"url": entry.data[CONF_URL]},
            errors=errors,
        )

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: Any) -> PriceBuddyOptionsFlow:
        """Return the options flow."""
        return PriceBuddyOptionsFlow()


class PriceBuddyOptionsFlow(OptionsFlowWithReload):
    """Handle the PriceBuddy options."""

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Ask for the poll interval."""
        if user_input is not None:
            return self.async_create_entry(
                data={CONF_SCAN_INTERVAL: int(user_input[CONF_SCAN_INTERVAL])}
            )

        current = self.config_entry.options.get(
            CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL_MINUTES
        )
        return self.async_show_form(
            step_id="init",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_SCAN_INTERVAL, default=current): NumberSelector(
                        NumberSelectorConfig(
                            min=MIN_SCAN_INTERVAL_MINUTES,
                            max=MAX_SCAN_INTERVAL_MINUTES,
                            step=1,
                            mode=NumberSelectorMode.BOX,
                            unit_of_measurement="min",
                        )
                    )
                }
            ),
        )
