import { LitElement, css, html, nothing } from "lit";
import type { PropertyValues, TemplateResult } from "lit";
import { property, state } from "lit/decorators.js";

import {
  defineElement,
  fireMoreInfo,
  formatPrice,
  registerCustomCard,
  relativeTime,
} from "./common";
import { DOMAIN } from "./config";
import type { HassEntity, HomeAssistant } from "./config";
import { PRODUCT_EDITOR_TYPE } from "./product-editor";
import "./product-editor";
import { paletteStyles } from "./palette";

export const PRODUCT_CARD_TYPE = "pricebuddy-product-card";

export interface ProductCardConfig {
  type: string;
  entity?: string;
  show_meter?: boolean;
  show_buttons?: boolean;
  pricebuddy_green?: boolean;
}

export const PRODUCT_DEFAULTS = {
  show_meter: true,
  show_buttons: true,
  pricebuddy_green: true,
};

/** The registry entry that Home Assistant keeps for an entity, with its device. */
interface RegistryEntry {
  entity_id: string;
  platform?: string;
  translation_key?: string;
  device_id?: string;
}

type Tone = "great" | "good" | "fair" | "pricey" | "wait" | "unknown";
type Colour = "good" | "bad" | "flat";

// The same verdict rules as PriceBuddy's product card (ProductCardDto).
const ABOUT_AVERAGE_PERCENT = 3;

const TONE_LABELS: Record<Tone, string> = {
  great: "Great price",
  good: "Good price",
  fair: "Fair price",
  pricey: "Pricey",
  wait: "Wait",
  unknown: "Too early",
};

function verdictTone(key: unknown, lowConfidence: boolean): Tone {
  if (lowConfidence) {
    return "unknown";
  }
  switch (key) {
    case "great":
      return "great";
    case "good":
      return "good";
    case "average":
      return "fair";
    case "pricey":
      return "pricey";
    case "wait":
      return "wait";
    default:
      return "unknown";
  }
}

function verdictColour(tone: Tone): Colour {
  if (tone === "great" || tone === "good") {
    return "good";
  }
  if (tone === "pricey" || tone === "wait") {
    return "bad";
  }
  return "flat";
}

function priceTone(current: number, average: number): Colour {
  if (average <= 0 || current <= 0) {
    return "flat";
  }
  const percent = Math.round(((current - average) / average) * 100);
  if (Math.abs(percent) < ABOUT_AVERAGE_PERCENT) {
    return "flat";
  }
  return current < average ? "good" : "bad";
}

function num(value: unknown): number | null {
  return typeof value === "number" && Number.isFinite(value) ? value : null;
}

/** Return the first PriceBuddy price sensor, for the default card. */
function findPriceSensor(hass?: HomeAssistant): string | undefined {
  return Object.values((hass?.entities ?? {}) as Record<string, RegistryEntry | undefined>)
    .filter(
      (entry): entry is RegistryEntry =>
        !!entry && entry.platform === DOMAIN && entry.translation_key === "price",
    )
    .map((entry) => entry.entity_id)
    .sort()[0];
}

export class PricebuddyProductCard extends LitElement {
  static styles = [
    paletteStyles,
    css`
      :host {
        display: block;
      }

      ha-card {
        padding: var(--pb-pad);
        display: flex;
        flex-direction: column;
        gap: 14px;
        color: var(--primary-text-color);
      }

      .top {
        display: flex;
        align-items: flex-start;
        gap: 12px;
      }

      .top .thumb {
        width: 56px;
        height: 56px;
      }

      .heading {
        flex: 1 1 auto;
        min-width: 0;
        display: flex;
        flex-direction: column;
        gap: 2px;
      }

      .title {
        display: -webkit-box;
        -webkit-line-clamp: 2;
        -webkit-box-orient: vertical;
        overflow: hidden;
        font-size: var(--ha-font-size-l, 16px);
        font-weight: var(--ha-font-weight-medium, 500);
        line-height: 22px;
      }

      a.title:hover {
        text-decoration: underline;
        text-underline-offset: 3px;
      }

      .sub {
        color: var(--secondary-text-color);
        font-size: var(--ha-font-size-s, 12px);
        line-height: 18px;
      }

      .pill {
        flex: none;
        display: inline-flex;
        align-items: center;
        height: 22px;
        padding: 0 9px;
        border-radius: 999px;
        font-size: 12px;
        font-weight: 600;
        white-space: nowrap;
      }

      .pill.great {
        background: var(--pb-brand);
        color: var(--pb-on-brand);
      }

      .pill.good {
        background: var(--pb-good-bg);
        color: var(--pb-good-text);
      }

      .pill.fair,
      .pill.unknown {
        background: var(--pb-neutral-bg);
        color: var(--secondary-text-color);
      }

      .pill.pricey {
        background: var(--pb-bad-bg);
        color: var(--pb-bad-text);
      }

      .pill.wait {
        background: var(--pb-bad);
        color: var(--pb-on-bad);
      }

      .price-row {
        display: flex;
        align-items: baseline;
        flex-wrap: wrap;
        gap: 4px 8px;
      }

      .price {
        border: none;
        background: none;
        padding: 0;
        color: inherit;
        font: inherit;
        font-size: 32px;
        font-weight: 700;
        line-height: 38px;
        letter-spacing: -0.01em;
        font-variant-numeric: tabular-nums;
        cursor: pointer;
      }

      .store {
        color: var(--secondary-text-color);
        font-size: var(--ha-font-size-m, 14px);
      }

      .delta {
        margin-top: 2px;
        display: flex;
        flex-wrap: wrap;
        align-items: center;
        gap: 6px 10px;
        color: var(--secondary-text-color);
        font-size: var(--ha-font-size-s, 13px);
        font-variant-numeric: tabular-nums;
      }

      .target {
        display: inline-flex;
        align-items: center;
        gap: 3px;
        height: 20px;
        padding: 0 8px;
        border-radius: 999px;
        background: var(--pb-alert-bg);
        color: var(--pb-alert-text);
        font-size: 11px;
        font-weight: 600;
      }

      .target ha-icon {
        --mdc-icon-size: 12px;
      }

      .meter {
        position: relative;
        height: 6px;
        margin: 6px 8px 0;
        border-radius: 999px;
        background: var(--pb-neutral-bg);
        box-shadow: inset 0 0 0 1px var(--divider-color);
      }

      .meter .avg,
      .meter .goal {
        position: absolute;
        top: -4px;
        width: 2px;
        height: 14px;
        margin-left: -1px;
        border-radius: 2px;
        background: var(--secondary-text-color);
      }

      .meter .goal {
        background: var(--pb-alert);
      }

      .meter .dot {
        position: absolute;
        top: -5px;
        width: 16px;
        height: 16px;
        margin-left: -8px;
        box-sizing: border-box;
        border-radius: 999px;
        border: 3px solid var(--card-background-color, #fff);
        box-shadow: 0 0 0 1px var(--divider-color);
        background: var(--secondary-text-color);
      }

      .meter .dot.good {
        background: var(--pb-brand);
      }

      .meter .dot.bad {
        background: var(--pb-bad);
      }

      .labels {
        display: flex;
        justify-content: space-between;
        gap: 4px;
        margin-top: 10px;
        font-size: 11px;
        color: var(--secondary-text-color);
        font-variant-numeric: tabular-nums;
      }

      .labels span {
        padding: 2px 7px;
        border-radius: 10px;
        box-shadow: inset 0 0 0 1px var(--divider-color);
        white-space: nowrap;
      }

      .footer {
        display: flex;
        align-items: center;
        flex-wrap: wrap;
        gap: 8px 12px;
        margin: 0 calc(var(--pb-pad) * -1) calc(var(--pb-pad) * -1);
        padding: 12px var(--pb-pad);
        border-top: 1px solid var(--divider-color);
      }

      .reason {
        flex: 1 1 auto;
        min-width: 0;
        color: var(--secondary-text-color);
        font-size: var(--ha-font-size-m, 14px);
      }

      .actions {
        display: flex;
        gap: 8px;
        margin-left: auto;
      }

      .button {
        display: inline-flex;
        align-items: center;
        gap: 6px;
        height: 36px;
        padding: 0 14px;
        border-radius: 8px;
        font-size: var(--ha-font-size-m, 14px);
        font-weight: var(--ha-font-weight-medium, 500);
        white-space: nowrap;
        box-shadow: inset 0 0 0 1px var(--divider-color);
      }

      .button ha-icon {
        --mdc-icon-size: 18px;
      }

      .button:hover {
        background: var(--pb-neutral-bg);
      }

      .button.buy {
        background: var(--pb-brand);
        color: var(--pb-on-brand);
        box-shadow: none;
      }

      .button.buy:hover {
        filter: brightness(0.92);
      }

      @media (prefers-reduced-motion: no-preference) {
        .button {
          transition:
            background-color 120ms ease,
            filter 120ms ease;
        }
      }
    `,
  ];

  @property({ attribute: false }) public hass?: HomeAssistant;

  @state() private _config?: ProductCardConfig;

  @state() private _imageFailed = false;

  public static getConfigElement(): HTMLElement {
    return document.createElement(PRODUCT_EDITOR_TYPE);
  }

  public static getStubConfig(hass?: HomeAssistant): Partial<ProductCardConfig> {
    const entity = findPriceSensor(hass);
    return entity ? { entity } : {};
  }

  public setConfig(config: ProductCardConfig): void {
    if (!config || typeof config !== "object") {
      throw new Error("Invalid configuration");
    }
    if (config.entity !== undefined && typeof config.entity !== "string") {
      throw new Error("entity must be an entity id");
    }
    this._config = config;
  }

  public getCardSize(): number {
    return 5;
  }

  public getGridOptions() {
    return { columns: "full", min_columns: 6 };
  }

  private _entityId(): string | undefined {
    return this._config?.entity || findPriceSensor(this.hass);
  }

  /** The "Last update" sensor of the same product device. */
  private _lastUpdateEntity(entityId: string): HassEntity | undefined {
    const entities = (this.hass?.entities ?? {}) as Record<string, RegistryEntry | undefined>;
    const deviceId = entities[entityId]?.device_id;
    if (!deviceId) {
      return undefined;
    }
    const match = Object.values(entities).find(
      (entry) =>
        !!entry &&
        entry.device_id === deviceId &&
        entry.platform === DOMAIN &&
        entry.translation_key === "last_update",
    );
    return match ? this.hass?.states[match.entity_id] : undefined;
  }

  protected shouldUpdate(changed: PropertyValues): boolean {
    if (changed.size !== 1 || !changed.has("hass")) {
      return true;
    }
    const previous = changed.get("hass") as HomeAssistant | undefined;
    const entityId = this._entityId();
    if (!previous || !entityId || !this.hass) {
      return true;
    }
    const updated = this._lastUpdateEntity(entityId)?.entity_id;
    return (
      previous.states[entityId] !== this.hass.states[entityId] ||
      (!!updated && previous.states[updated] !== this.hass.states[updated]) ||
      previous.themes?.darkMode !== this.hass.themes?.darkMode ||
      previous.entities !== this.hass.entities
    );
  }

  protected willUpdate(changed: PropertyValues): void {
    this.toggleAttribute("dark", !!this.hass?.themes?.darkMode);
    this.toggleAttribute("ha-green", this._config?.pricebuddy_green === false);
    if (changed.has("_config")) {
      this._imageFailed = false;
    }
  }

  protected render() {
    if (!this._config || !this.hass) {
      return nothing;
    }
    const entityId = this._entityId();
    const entity = entityId ? this.hass.states[entityId] : undefined;
    if (!entityId || !entity) {
      return html`<ha-card>
        <ha-alert alert-type="warning">
          ${entityId
            ? html`The entity <code>${entityId}</code> is not available.`
            : "Select a PriceBuddy price sensor in the card editor."}
        </ha-alert>
      </ha-card>`;
    }

    const showMeter = this._config.show_meter ?? PRODUCT_DEFAULTS.show_meter;
    const showButtons = this._config.show_buttons ?? PRODUCT_DEFAULTS.show_buttons;
    const a = entity.attributes;
    const currency = (a.unit_of_measurement as string | undefined) ?? null;
    const price = entity.state === "unknown" || entity.state === "unavailable" ? null : Number(entity.state);
    const unitPrice = num(a.unit_price) ?? price;
    const title = (a.title as string | undefined) ?? (a.friendly_name as string | undefined) ?? entityId;
    const tone = verdictTone(a.verdict, a.low_confidence === true);
    const hasVerdict = a.verdict !== undefined;
    const storeCount = num(a.store_count) ?? (Array.isArray(a.listings) ? a.listings.length : 0);
    const updated = relativeTime(this.hass, this._lastUpdateEntity(entityId)?.state);
    const productUrl = a.product_url as string | undefined;
    const storeUrl = a.url as string | undefined;
    const image = !this._imageFailed ? (a.entity_picture as string | undefined) : undefined;

    const sub = [
      storeCount ? `${storeCount} ${storeCount === 1 ? "store" : "stores"}` : null,
      updated ? `updated ${updated}` : null,
    ]
      .filter(Boolean)
      .join(" · ");

    return html`
      <ha-card>
        <div class="top">
          ${this._link(
            productUrl,
            html`<div class="thumb">
              ${image
                ? html`<img
                    src=${image}
                    alt=""
                    loading="lazy"
                    referrerpolicy="no-referrer"
                    @error=${() => (this._imageFailed = true)}
                  />`
                : html`<ha-icon class="fallback" icon="mdi:tag-outline"></ha-icon>`}
            </div>`,
            `${title}. Open in PriceBuddy.`,
          )}
          <div class="heading">
            ${productUrl
              ? html`<a class="title" href=${productUrl} target="_blank" rel="noopener noreferrer"
                  >${title}</a
                >`
              : html`<span class="title">${title}</span>`}
            ${sub ? html`<span class="sub">${sub}</span>` : nothing}
          </div>
          ${hasVerdict
            ? html`<span
                class="pill ${tone}"
                title=${tone === "unknown"
                  ? "Not enough price history for a verdict yet"
                  : String(a.verdict_text ?? TONE_LABELS[tone])}
                >${TONE_LABELS[tone]}</span
              >`
            : nothing}
        </div>

        <div>
          <div class="price-row">
            <button
              class="price"
              title="Show the price history"
              aria-label=${`${formatPrice(this.hass, price, currency)}. Show the price history.`}
              @click=${() => fireMoreInfo(this, entityId)}
            >
              ${formatPrice(this.hass, price, currency)}
            </button>
            ${a.store ? html`<span class="store">@${a.store}</span>` : nothing}
          </div>
          ${this._renderDelta(unitPrice, price, currency)}
        </div>

        ${showMeter ? this._renderMeter(unitPrice, currency, tone) : nothing}
        ${this._renderFooter(tone, hasVerdict, price, showButtons, storeCount, productUrl, storeUrl)}
      </ha-card>
    `;
  }

  private _link(url: string | undefined, content: TemplateResult, label: string): TemplateResult {
    return url
      ? html`<a href=${url} target="_blank" rel="noopener noreferrer" aria-label=${label}
          >${content}</a
        >`
      : content;
  }

  private _renderDelta(
    unitPrice: number | null,
    price: number | null,
    currency: string | null,
  ): TemplateResult | typeof nothing {
    const a = this.hass!.states[this._entityId()!]!.attributes;
    const average = num(a.average_price);
    const target = num(a.target_price);
    let text: string | null = null;
    if (average !== null && unitPrice !== null) {
      const tone = priceTone(unitPrice, average);
      const amount = formatPrice(this.hass, Math.abs(average - unitPrice), currency);
      text =
        tone === "good"
          ? `${amount} below average`
          : tone === "bad"
            ? `${amount} above average`
            : average > 0
              ? "At its average price"
              : null;
      if (text && price !== null && unitPrice !== price) {
        text += " (unit price)";
      }
    }
    const targetChip =
      target !== null
        ? html`<span class="target"
            ><ha-icon icon="mdi:bullseye-arrow"></ha-icon>${a.target_reached === true ||
            (price !== null && a.in_stock !== false && price <= target)
              ? "Target price hit"
              : `Alert at ${formatPrice(this.hass, target, currency)}`}</span
          >`
        : nothing;
    if (!text && target === null) {
      return nothing;
    }
    return html`<div class="delta">${text ? html`<span>${text}</span>` : nothing}${targetChip}</div>`;
  }

  private _renderMeter(
    current: number | null,
    currency: string | null,
    tone: Tone,
  ): TemplateResult | typeof nothing {
    const a = this.hass!.states[this._entityId()!]!.attributes;
    const low = num(a.lowest_price);
    const high = num(a.highest_price);
    const average = num(a.average_price);
    if (low === null || high === null || average === null || current === null) {
      return nothing;
    }
    const span = high - low;
    const position = (value: number) =>
      span > 0 ? Math.min(100, Math.max(0, ((value - low) / span) * 100)) : 50;
    const target = num(a.target_price);
    const showTarget = target !== null && target >= low && target <= high && span > 0;
    return html`<div>
      <div
        class="meter"
        role="img"
        aria-label=${`Price range from ${formatPrice(this.hass, low, currency)} to ${formatPrice(this.hass, high, currency)}. Average ${formatPrice(this.hass, average, currency)}.`}
      >
        <span class="avg" style="left:${position(average)}%"></span>
        ${showTarget
          ? html`<span class="goal" style="left:${position(target!)}%" title="Target price"></span>`
          : nothing}
        <span class="dot ${verdictColour(tone)}" style="left:${position(current)}%"></span>
      </div>
      <div class="labels">
        <span>Low ${formatPrice(this.hass, low, currency)}</span>
        <span>Avg ${formatPrice(this.hass, average, currency)}</span>
        <span>High ${formatPrice(this.hass, high, currency)}</span>
      </div>
    </div>`;
  }

  /** The footer text, with PriceBuddy's verdictReason rules. */
  private _reason(tone: Tone, hasVerdict: boolean, price: number | null): string | null {
    const a = this.hass!.states[this._entityId()!]!.attributes;
    if (!hasVerdict || price === null) {
      return null;
    }
    if (tone === "unknown") {
      return "Not enough price history yet";
    }
    if (a.all_time_low === true) {
      return "Lowest price on record";
    }
    const cheaper = num(a.percent_cheaper_than);
    if (cheaper === null) {
      return null;
    }
    if (verdictColour(tone) === "bad") {
      return cheaper === 0
        ? "Highest price on record"
        : `Cheaper than only ${cheaper}% of recorded days`;
    }
    return `Cheaper than ${cheaper}% of recorded days`;
  }

  private _renderFooter(
    tone: Tone,
    hasVerdict: boolean,
    price: number | null,
    showButtons: boolean,
    storeCount: number,
    productUrl: string | undefined,
    storeUrl: string | undefined,
  ): TemplateResult | typeof nothing {
    const reason = this._reason(tone, hasVerdict, price);
    const buttons = showButtons && (productUrl || storeUrl);
    if (!reason && !buttons) {
      return nothing;
    }
    return html`<div class="footer">
      <span class="reason">${reason ?? ""}</span>
      ${buttons
        ? html`<div class="actions">
            ${productUrl
              ? html`<a
                  class="button"
                  href=${productUrl}
                  target="_blank"
                  rel="noopener noreferrer"
                  aria-label=${`${storeCount} ${storeCount === 1 ? "listing" : "listings"}. Open in PriceBuddy.`}
                  ><ha-icon icon="mdi:format-list-bulleted"></ha-icon>${storeCount}
                  ${storeCount === 1 ? "listing" : "listings"}</a
                >`
              : nothing}
            ${storeUrl
              ? html`<a
                  class="button buy"
                  href=${storeUrl}
                  target="_blank"
                  rel="noopener noreferrer"
                  aria-label="Buy. Open the store page."
                  >Buy<ha-icon icon="mdi:open-in-new"></ha-icon
                ></a>`
              : nothing}
          </div>`
        : nothing}
    </div>`;
  }
}

defineElement(PRODUCT_CARD_TYPE, PricebuddyProductCard);

registerCustomCard({
  type: PRODUCT_CARD_TYPE,
  name: "PriceBuddy product",
  description: "One PriceBuddy product: price, verdict, price range and a Buy button.",
  preview: true,
  documentationURL: "https://github.com/jez500/pricebuddy-homeassistant#product-card",
});
