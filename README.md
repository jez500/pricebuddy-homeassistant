# <img src="https://raw.githubusercontent.com/jez500/pricebuddy-homeassistant/main/custom_components/pricebuddy/brand/icon.png" width="40" height="40" alt=""> PriceBuddy for Home Assistant

**Your deals, on the dashboard you already look at. Know when a price drops without opening another app.**

This integration brings [PriceBuddy](https://github.com/jez500/pricebuddy), the open source, self-hosted price tracker, into Home Assistant. Your tracked products become sensors, your current deals show up on your dashboard, and a price drop can trigger any automation you like: a phone notification, a message on the kitchen speaker, or a light that turns green when the TV you want finally goes on sale.

PriceBuddy does the watching. Home Assistant tells you about it, where and how you want.

[PriceBuddy](https://github.com/jez500/pricebuddy) · [Install](#installation) · [Set it up](#set-it-up) · [Dashboard cards](#dashboard-cards) · [Automation examples](#automation-examples) · [PriceBuddy docs](https://pricebuddy.jez.me?ref=pb-ha)

| Deals card | Product card |
| --- | --- |
| ![The PriceBuddy deals card in Home Assistant](https://raw.githubusercontent.com/jez500/pricebuddy-homeassistant/main/screenshots/ha_deal_list.png) | ![The PriceBuddy product card in Home Assistant](https://raw.githubusercontent.com/jez500/pricebuddy-homeassistant/main/screenshots/ha_product.png) |

## Why install it?

PriceBuddy is great at watching prices, but you still have to go and look. Home Assistant is the screen that is already on the wall, the app that is already on your phone, and the thing that already runs your automations. Put the two together and a deal comes to you.

Use it to:

- see today's good buys on your main dashboard, next to the weather and the bins
- get a notification the moment a price drops, with the product image and a link to the store
- react when a product hits your target price, in whatever way Home Assistant can
- keep an eye on a few big-ticket items with a card that shows whether today's price is actually good
- spot broken listings before they cost you a deal

## Features

### Two dashboard cards, built in

A **deals card** lists your current deals, with images, stores, prices and tags such as "Lowest ever" and "Good buy". A **product card** shows one product the way PriceBuddy does: the verdict ("Great price"), how far the price is from the average, and where it sits between the lowest and highest price on record. Both cards come with the integration. There is no extra resource to add and nothing else to install.

### A sensor for every product

Each product gets its own device, with its best price, best store, trend, stock status and more. New products appear on their own, and deleted products go away.

### Deals you can automate

Sensors count your good deals, lowest prices, targets reached and listings that need attention. Each one also lists the products, so templates and cards can show them.

### Events for price drops and new deals

The integration fires `pricebuddy_price_drop` when a price goes down and `pricebuddy_new_deal` when a product becomes a deal. Hook them up to notifications, scripts or anything else.

### PriceBuddy's own verdict

The integration reads the same price statistics that PriceBuddy shows: the lowest, average and highest price, the deal score, and whether today is the lowest price on record. You get PriceBuddy's verdict, not a guess.

### Looks at home in your theme

The cards use your Home Assistant theme in light and dark mode. Deal colours follow PriceBuddy, or you can switch to the green of your own theme.

### Read only and local

The integration talks only to your own PriceBuddy server, with an API token you create. It reads your data and never changes your products.

## Requirements

- A running [PriceBuddy](https://github.com/jez500/pricebuddy) server that Home Assistant can reach
- Home Assistant 2025.9 or later. The integration icon needs Home Assistant 2026.3 or later.

## Installation

### HACS (recommended)

[![Open your Home Assistant instance and open this repository in HACS.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=jez500&repository=pricebuddy-homeassistant&category=integration)

Or add it by hand:

1. In HACS, open the menu (top right) and select **Custom repositories**.
2. Add `https://github.com/jez500/pricebuddy-homeassistant` with the type **Integration**.
3. Search for **PriceBuddy** and select **Download**.
4. Restart Home Assistant.

HACS tells you when there is an update.

### Manual

1. Download this repository. On GitHub, select **Code > Download ZIP**, or clone it:

   ```shell
   git clone https://github.com/jez500/pricebuddy-homeassistant.git
   ```

2. Find the `config` folder of Home Assistant. It is the folder that contains `configuration.yaml`. In the Docker image it is `/config`.
3. Copy the whole `custom_components/pricebuddy` folder into `config/custom_components/`. Create `custom_components` if it does not exist yet. The result is:

   ```text
   config/
   ├── configuration.yaml
   └── custom_components/
       └── pricebuddy/
           ├── __init__.py
           ├── manifest.json
           ├── brand/
           ├── frontend/
           └── ...
   ```

   Copy the folder with everything in it. The `frontend` folder holds the dashboard cards and the `brand` folder holds the icon.
4. Restart Home Assistant. A full restart is needed. Reloading the YAML is not enough.

To update a manual install, replace the `pricebuddy` folder with the new one, restart Home Assistant, and refresh your browser.

## Set it up

### 1. Create an API token in PriceBuddy

1. In PriceBuddy, open the user menu (top right) and select **API tokens**.
2. Create a token. If you give it custom permissions, select:
   - `product:pagination` in the **Product** section. This one is required.
   - `product:detail` in the **Product** section. Recommended: the integration uses it to read PriceBuddy's price statistics and verdict, and the product card needs it for its verdict and price range.
   - **Read the authenticated account** in the **Custom endpoints** section. Optional: it lets Home Assistant tell two PriceBuddy accounts on the same server apart.
3. Copy the token. PriceBuddy shows it only once.

### 2. Add the integration in Home Assistant

[![Open your Home Assistant instance and start setting up PriceBuddy.](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=pricebuddy)

1. Go to **Settings > Devices & services > Add integration** and select **PriceBuddy**.
2. Enter your PriceBuddy URL, for example `http://192.168.1.20:8080`, and paste the token.

That's it. Your products appear as devices, and the dashboard cards are ready to add.

Home Assistant reads PriceBuddy every 15 minutes. To change that, select **Configure** on the integration. This only changes how often Home Assistant asks PriceBuddy. PriceBuddy still checks the stores on its own schedule.

If PriceBuddy rejects the token later, Home Assistant asks you for a new one.

## Dashboard cards

The integration includes two dashboard cards. You do not need to add a resource or install anything else.

1. Edit a dashboard and select **Add card**.
2. Search for **PriceBuddy deals** or **PriceBuddy product** and select it.

Both cards have a visual editor, so you can set every option without YAML.

Both cards use the colours of your Home Assistant theme, so light mode, dark mode and custom themes work. The deal colours come from PriceBuddy: teal for a good price, violet for a target price, amber for a problem and rose for a high price. Turn off **Use PriceBuddy green** (`pricebuddy_green: false`) to use the `--green-color` of your theme for a good price instead. A theme can also change each colour with these variables: `--pricebuddy-brand`, `--pricebuddy-on-brand`, `--pricebuddy-good-bg`, `--pricebuddy-good-text`, `--pricebuddy-alert`, `--pricebuddy-alert-bg`, `--pricebuddy-alert-text`, `--pricebuddy-warn`, `--pricebuddy-warn-bg`, `--pricebuddy-warn-text`, `--pricebuddy-bad`, `--pricebuddy-on-bad`, `--pricebuddy-bad-bg` and `--pricebuddy-bad-text`.

### Deals card

![The PriceBuddy deals card](https://raw.githubusercontent.com/jez500/pricebuddy-homeassistant/main/screenshots/ha_deal_list.png)

The deals card lists your current deals. It finds the PriceBuddy sensors itself, so the smallest card is:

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

![The PriceBuddy product card](https://raw.githubusercontent.com/jez500/pricebuddy-homeassistant/main/screenshots/ha_product.png)

The product card shows one product, as on the PriceBuddy dashboard: the price and store, the verdict (for example "Great price"), the distance from the average price, the price range with the average and your target price, and the Listings and Buy buttons.

```yaml
type: custom:pricebuddy-product-card
entity: sensor.xbox_wireless_controller_price
```

| Option | Default | Description |
| --- | --- | --- |
| `entity` | the first PriceBuddy price sensor | The **Price** sensor of a product. |
| `show_meter` | `true` | Show the price range (low, average and high). |
| `show_buttons` | `true` | Show the Listings button (opens PriceBuddy) and the Buy button (opens the store). |
| `pricebuddy_green` | `true` | Use PriceBuddy teal for a good price. Set `false` to use the theme's `--green-color`. |

Select the price to open the price history. The verdict, the price range and the footer text need the `product:detail` ability on the API token. Without it, the card shows the price and the store only.

## Automation examples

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
        entity_id: binary_sensor.xbox_wireless_controller_target_price_reached
        to: "on"
    actions:
      - action: notify.notify
        data:
          message: "The Xbox controller is at your target price."
```

### List the current deals in a Markdown card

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

The integration adds the entities of new products and removes the devices of deleted products after each poll.

The deal entities use the products-list tabs of PriceBuddy (`filter[segment]`). An older PriceBuddy version without that filter still works, but without the deal entities.

### Events

| Event | When | Data |
| --- | --- | --- |
| `pricebuddy_price_drop` | The price of a product is lower than at the previous poll | `product_id`, `title`, `price`, `previous_price`, `drop`, `drop_percent`, `currency`, `store`, `url`, `product_url`, `image` |
| `pricebuddy_new_deal` | A product moves onto the **Good to buy** or the **Lowest** tab | `deal` (`good` or `lowest`), plus the same product data |

The integration does not fire events on the first poll after Home Assistant starts.

## PriceBuddy tools

The Home Assistant integration is one of a small family of PriceBuddy tools.

| Tool | What it is for |
| --- | --- |
| [PriceBuddy](https://github.com/jez500/pricebuddy) | The self-hosted price tracker itself. Track products across stores, keep the price history and get notified. |
| [PriceBuddy CLI](https://github.com/jez500/pricebuddy-cli) | Command-line access for humans and agents, including MCP. |
| [PriceBuddy Companion](https://chromewebstore.google.com/detail/pricebuddy-companion/khmeibbaaegidkjlkbckgnhfgpgfgnoe) | Chrome/Edge extension. Track a product from the page you are on. |

## Contributing and development

Contributions are welcome. Open an issue or pull request if you have a bug fix, a card idea or a documentation change.

### Integration

```shell
uv venv .venv
uv pip install --python .venv/bin/python -r requirements_test.txt
.venv/bin/python -m pytest
uvx ruff check custom_components tests
uvx ruff format custom_components tests
```

GitHub Actions runs these checks, the card build and the Home Assistant and HACS validators on every pull request. See `.github/workflows/ci.yml`.

### Dashboard cards

The card source is in `frontend/` (TypeScript and Lit). The build writes one file, `custom_components/pricebuddy/frontend/pricebuddy-deals-card.js`, with Lit included. Commit that file, because Home Assistant serves it from the integration.

```shell
cd frontend
npm install
npm run build   # type-check and build the minified card
npm run dev     # rebuild an unminified card on each change
```

Change the version in `custom_components/pricebuddy/manifest.json` for each release. The browser loads the card with that version in the URL, so a new version replaces the cached card.

## Supporting development

See [supporting the project](https://pricebuddy.jez.me/support-project.html) for ways to help keep PriceBuddy moving.

## License

PriceBuddy for Home Assistant is licensed under the [GNU General Public License v3.0](LICENSE).
