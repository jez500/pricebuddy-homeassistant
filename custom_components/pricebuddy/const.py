"""Constants for the PriceBuddy integration."""

from __future__ import annotations

from datetime import timedelta
from typing import Final

DOMAIN: Final = "pricebuddy"

CONF_SCAN_INTERVAL: Final = "scan_interval"

# The bundled Lovelace card.
CARD_URL_BASE: Final = "/pricebuddy"
CARD_FILENAME: Final = "pricebuddy-deals-card.js"

DEFAULT_SCAN_INTERVAL_MINUTES: Final = 15
MIN_SCAN_INTERVAL_MINUTES: Final = 5
MAX_SCAN_INTERVAL_MINUTES: Final = 1440
DEFAULT_SCAN_INTERVAL: Final = timedelta(minutes=DEFAULT_SCAN_INTERVAL_MINUTES)

# Tabs of the PriceBuddy products list, as exposed by `filter[segment]`.
SEGMENT_GOOD: Final = "good"
SEGMENT_LOWEST: Final = "lowest"
SEGMENT_ALERTS: Final = "alerts"
SEGMENT_ATTENTION: Final = "attention"
SEGMENTS: Final = (SEGMENT_GOOD, SEGMENT_LOWEST, SEGMENT_ALERTS, SEGMENT_ATTENTION)

# Events that automations can trigger on.
EVENT_PRICE_DROP: Final = "pricebuddy_price_drop"
EVENT_NEW_DEAL: Final = "pricebuddy_new_deal"

# Stock values that PriceBuddy treats as "in stock". An empty value counts as
# in stock, because most stores do not publish availability.
IN_STOCK_VALUES: Final = frozenset({None, "", "in_stock", "InStock"})

TRENDS: Final = ["up", "down", "lowest", "none"]

# The number of deals listed in a summary sensor's attributes. HA keeps state
# attributes in the recorder, so the list must stay small.
MAX_LISTED_DEALS: Final = 20
