# PriceBuddy for Home Assistant

A Home Assistant integration for [PriceBuddy](https://github.com/jez500/pricebuddy), the self-hosted price tracker.
It shows your tracked products, their prices and your current deals in Home Assistant, and it fires
events that automations can use, for example to send a notification when a price drops.

The integration only reads data from PriceBuddy. It does not change your products.

## What you get

### PriceBuddy device

| Entity | State | Attributes |
| --- | --- | --- |
| `sensor.pricebuddy_tracked_products` | Number of products | |
| `sensor.pricebuddy_good_deals` | Number of products on the **Good to buy** tab | `products`: up to 20 deals with title, price, target price, store, store URL, PriceBuddy URL, image, trend and the entity id of the price sensor |
| `sensor.pricebuddy_at_lowest_price` | Number of products on the **Lowest** tab | `products` |
| `sensor.pricebuddy_target_price_reached` | Number of products with an in-stock price at or below the target price | `products` |
| `sensor.pricebuddy_needs_attention` | Number of products on the **Attention** tab | `products` |

### One device for each product

| Entity | State |
| --- | --- |
| `sensor.<product>_price` | The price at the cheapest store that has the product in stock. The unit is the currency. The entity picture is the product image. The attributes list every store listing and, with the `product:detail` ability, PriceBuddy's statistics and verdict: `lowest_price`, `average_price`, `highest_price`, `verdict`, `verdict_text`, `deal_score`, `all_time_low` and `percent_cheaper_than`. |
| `sensor.<product>_last_update` | When PriceBuddy last updated the product. A price check updates it. This is a diagnostic sensor. |
| `sensor.<product>_best_store` | The name of that store |
| `sensor.<product>_trend` | `up`, `down`, `lowest` or `none` |
| `binary_sensor.<product>_good_deal` | On when the product is on the **Good to buy** tab |
| `binary_sensor.<product>_lowest_price` | On when the product is at its lowest recorded price |
| `binary_sensor.<product>_target_price_reached` | On when an in-stock store price is at or below the target price. Unknown when the product has no target. |
| `binary_sensor.<product>_in_stock` | On when one store has the product in stock |
| `binary_sensor.<product>_needs_attention` | On when a listing failed its last check or has no price yet |

The integration adds the entities of new products and removes the devices of deleted products
after each poll.

The deal entities use the products-list tabs of PriceBuddy (`filter[segment]`). An older PriceBuddy
version without that filter still works, but without the deal entities.

### Events

| Event | When | Data |
| --- | --- | --- |
| `pricebuddy_price_drop` | The price of a product is lower than at the previous poll | `product_id`, `title`, `price`, `previous_price`, `drop`, `drop_percent`, `currency`, `store`, `url`, `product_url`, `image` |
| `pricebuddy_new_deal` | A product moves onto the **Good to buy** or the **Lowest** tab | `deal` (`good` or `lowest`), plus the same product data |

The integration does not fire events on the first poll after Home Assistant starts.

## Installation

### HACS

1. In HACS, open the menu and select **Custom repositories**.
2. Add `https://github.com/jez500/pricebuddy-homeassistant` with the type **Integration**.
3. Install **PriceBuddy** and restart Home Assistant.

### Manual

Copy `custom_components/pricebuddy` to the `custom_components` folder of your Home Assistant
configuration, then restart Home Assistant.

## Configuration

1. In PriceBuddy, open the user menu (top right) and select **API tokens**. Create a token.
   - For a token with custom permissions, select `product:pagination` in the **Product** section.
   - Also select `product:detail` in the **Product** section. Home Assistant uses it to read the price
     statistics and the verdict of each product (lowest, average and highest price, and "Great price").
     It is optional, but the product card needs it for its verdict and price range.
   - Also select **Read the authenticated account** in the **Custom endpoints** section. Home Assistant
     uses it to tell two PriceBuddy accounts on the same server apart. It is optional.
2. Copy the token. PriceBuddy shows it only once.
3. In Home Assistant, go to **Settings > Devices & services > Add integration** and select **PriceBuddy**.
4. Enter the PriceBuddy URL, for example `http://192.168.1.20:8080`, and the token.

Home Assistant reads PriceBuddy every 15 minutes. To change that, select **Configure** on the
integration. The poll interval does not change how often PriceBuddy checks the stores.

If PriceBuddy rejects the token later, Home Assistant asks you for a new token.

## Dashboard cards

The integration includes two dashboard cards. You do not need to add a resource or install anything
else.

1. Edit a dashboard and select **Add card**.
2. Search for **PriceBuddy deals** or **PriceBuddy product** and select it.

Both cards use the colours of your Home Assistant theme, so light mode, dark mode and custom themes
work. The deal colours come from PriceBuddy: teal for a good price, violet for a target price, amber
for a problem and rose for a high price. Turn off **Use PriceBuddy green** (`pricebuddy_green: false`)
to use the `--green-color` of your theme for a good price instead. A theme can also change each colour
with these variables: `--pricebuddy-brand`, `--pricebuddy-on-brand`, `--pricebuddy-good-bg`,
`--pricebuddy-good-text`, `--pricebuddy-alert`, `--pricebuddy-alert-bg`, `--pricebuddy-alert-text`,
`--pricebuddy-warn`, `--pricebuddy-warn-bg`, `--pricebuddy-warn-text`, `--pricebuddy-bad`,
`--pricebuddy-on-bad`, `--pricebuddy-bad-bg` and `--pricebuddy-bad-text`.

![PriceBuddy dashboard cards](docs/cards.png)
<!-- TODO: add a screenshot at docs/cards.png -->

### Deals card

The deals card lists your current deals. It finds the PriceBuddy sensors itself, so the smallest card
is:

```yaml
type: custom:pricebuddy-deals-card
```

A card with more options:

```yaml
type: custom:pricebuddy-deals-card
title: Deal hunting
layout: grid
max_items: 6
show_target_alert: true
sources:
  - target
  - good
  - lowest
```

All options are optional.

| Option | Default | Description |
| --- | --- | --- |
| `title` | `Deal hunting` | The card title. |
| `show_header_stats` | `true` | Show the counts (tracked, good, lowest, target, attention) under the title. Select a count to open its sensor. |
| `sources` | `[target, good, lowest]` | The deal lists to show, in order: `target`, `good`, `lowest`, `attention`. A product that is in more than one list shows once, with every tag that applies. |
| `max_items` | `8` | The maximum number of products. |
| `layout` | `list` | `list` for rows, or `grid` for image tiles. |
| `show_images` | `true` | Show the product images. |
| `show_store` | `true` | Show the store with the best price. |
| `show_tags` | `true` | Show the tags: "Under $X" (target price reached), "Lowest ever", "Good buy" and "Check listing". |
| `show_target_alert` | `false` | Show a banner that lists the products at or below their target price. |
| `show_attention_alert` | `false` | Show a banner that lists the products that need attention: a failed check, or a price outside the product's price range (an unusual price). |
| `pricebuddy_green` | `true` | Use PriceBuddy teal for a good price. Set `false` to use the theme's `--green-color`. |
| `entities` | found automatically | Set the sensor entity ids if you renamed them. Keys: `tracked`, `good`, `lowest`, `target`, `attention`. |

- Select a product to open it in PriceBuddy.
- Select the price to open the store page.
- Press and hold a product to open the history of its price sensor.

### Product card

The product card shows one product, as on the PriceBuddy dashboard: the price and store, the verdict
(for example "Great price"), the distance from the average price, the price range with the average
and your target price, and the Listings and Buy buttons.

```yaml
type: custom:pricebuddy-product-card
entity: sensor.seagate_ironwolf_4tb_price
```

| Option | Default | Description |
| --- | --- | --- |
| `entity` | the first PriceBuddy price sensor | The **Price** sensor of a product. |
| `show_meter` | `true` | Show the price range (low, average and high). |
| `show_buttons` | `true` | Show the Listings button (opens PriceBuddy) and the Buy button (opens the store). |
| `pricebuddy_green` | `true` | Use PriceBuddy teal for a good price. Set `false` to use the theme's `--green-color`. |

Select the price to open the price history. The verdict, the price range and the footer text need
the `product:detail` ability on the API token. Without it, the card shows the price and the store only.

## Examples

### Notify when a price drops

```yaml
automation:
  - alias: "PriceBuddy price drop"
    triggers:
      - trigger: event
        event_type: pricebuddy_price_drop
    actions:
      - action: notify.notify
        data:
          title: "Price drop: {{ trigger.event.data.title }}"
          message: >-
            {{ trigger.event.data.price }} {{ trigger.event.data.currency }} at
            {{ trigger.event.data.store }} (was {{ trigger.event.data.previous_price }})
          data:
            url: "{{ trigger.event.data.url }}"
            image: "{{ trigger.event.data.image }}"
```

### Notify when a product reaches its target price

```yaml
automation:
  - alias: "PriceBuddy target reached"
    triggers:
      - trigger: state
        entity_id: binary_sensor.seagate_ironwolf_4tb_target_price_reached
        to: "on"
    actions:
      - action: notify.notify
        data:
          message: "Seagate IronWolf 4TB is at your target price."
```

### Dashboard card with the current deals

```yaml
type: markdown
title: Good deals
content: >-
  {% for p in state_attr('sensor.pricebuddy_good_deals', 'products') or [] %}
  - [{{ p.title }}]({{ p.url }}): **{{ p.price }} {{ p.currency }}** at {{ p.store }}
  {% else %}
  No deals right now.
  {% endfor %}
```

## Development

### Integration

```bash
uv venv .venv
uv pip install --python .venv/bin/python pytest-homeassistant-custom-component
.venv/bin/python -m pytest
uvx ruff check custom_components tests
```

### Dashboard cards

The card source is in `frontend/` (TypeScript and Lit). The build writes one file,
`custom_components/pricebuddy/frontend/pricebuddy-deals-card.js`, with Lit included. Commit that
file, because Home Assistant serves it from the integration.

```bash
cd frontend
npm install
npm run build   # type-check and build the minified card
npm run dev     # rebuild an unminified card on each change
```

Change the version in `custom_components/pricebuddy/manifest.json` for each release. The browser
loads the card with that version in the URL, so a new version replaces the cached card.
