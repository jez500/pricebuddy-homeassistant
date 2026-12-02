import { LitElement, html, nothing } from "lit";
import type { PropertyValues, TemplateResult } from "lit";
import { property, state } from "lit/decorators.js";

import {
  CARD_TYPE,
  isUnavailable,
  resolveConfig,
  sensorProducts,
  validateConfig,
} from "./config";
import type {
  DealProduct,
  DealsCardConfig,
  HomeAssistant,
  ResolvedConfig,
  SensorKey,
  Source,
} from "./config";
import { defineElement, fireMoreInfo, formatPrice, registerCustomCard } from "./common";
import { EDITOR_TYPE } from "./editor";
import "./editor";
import { paletteStyles } from "./palette";
import "./product-card";
import { cardStyles } from "./styles";

const VERSION = "0.2.3";
const LONG_PRESS_MS = 500;

interface MergedDeal {
  product: DealProduct;
  tags: Set<Source>;
}

const STAT_ITEMS: { key: SensorKey; icon: string; label: string }[] = [
  { key: "tracked", icon: "mdi:tag-multiple-outline", label: "tracked" },
  { key: "good", icon: "mdi:sale-outline", label: "good" },
  { key: "lowest", icon: "mdi:arrow-collapse-down", label: "lowest" },
  { key: "target", icon: "mdi:bullseye-arrow", label: "target" },
  { key: "attention", icon: "mdi:alert-circle-outline", label: "attention" },
];

const SOURCE_NAMES: Record<Source, string> = {
  target: "Target price reached",
  good: "Good deals",
  lowest: "At lowest price",
  attention: "Needs attention",
};

export class PricebuddyDealsCard extends LitElement {
  static styles = [paletteStyles, cardStyles];

  @property({ attribute: false }) public hass?: HomeAssistant;

  @state() private _config?: DealsCardConfig;

  /** Image URLs that failed to load. Those rows show the fallback icon. */
  @state() private _failedImages = new Set<string>();

  private _pressTimer?: number;

  private _longPressed = false;

  public static getConfigElement(): HTMLElement {
    return document.createElement(EDITOR_TYPE);
  }

  /**
   * The card finds the PriceBuddy sensors itself (see resolveEntityId), so
   * the default card needs no options.
   */
  public static getStubConfig(): Partial<DealsCardConfig> {
    return {};
  }

  public setConfig(config: DealsCardConfig): void {
    validateConfig(config);
    this._config = config;
  }

  public getCardSize(): number {
    const config = this._resolved();
    if (!config) {
      return 3;
    }
    const items = Math.max(1, Math.min(config.max_items, this._deals(config).length));
    const header = config.show_header_stats ? 2 : 1;
    return config.layout === "grid" ? header + Math.ceil(items / 3) * 3 : header + items;
  }

  public getGridOptions() {
    return { columns: "full", min_columns: 6 };
  }

  private _resolved(): ResolvedConfig | undefined {
    return this._config ? resolveConfig(this._config, this.hass) : undefined;
  }

  /** Render again only when a PriceBuddy sensor or the theme mode changes. */
  protected shouldUpdate(changed: PropertyValues): boolean {
    if (changed.size !== 1 || !changed.has("hass")) {
      return true;
    }
    const previous = changed.get("hass") as HomeAssistant | undefined;
    const config = this._resolved();
    if (!previous || !config || !this.hass) {
      return true;
    }
    if (previous.themes?.darkMode !== this.hass.themes?.darkMode) {
      return true;
    }
    if (previous.entities !== this.hass.entities) {
      return true;
    }
    return Object.values(config.entities).some(
      (entityId) => previous.states[entityId] !== this.hass!.states[entityId],
    );
  }

  protected willUpdate(): void {
    this.toggleAttribute("dark", !!this.hass?.themes?.darkMode);
    this.toggleAttribute("ha-green", this._config?.pricebuddy_green === false);
  }

  /** Merge the deal sources in order. A product shows once, with every tag. */
  private _deals(config: ResolvedConfig): MergedDeal[] {
    const merged = new Map<number, MergedDeal>();
    for (const source of config.sources) {
      const entity = this.hass?.states[config.entities[source]];
      for (const product of sensorProducts(entity)) {
        const existing = merged.get(product.id);
        if (existing) {
          existing.tags.add(source);
        } else {
          merged.set(product.id, { product, tags: new Set([source]) });
        }
      }
    }
    // Also tag products from sources that the card does not list, so a good
    // deal that is also at its lowest price shows both chips.
    for (const source of ["target", "good", "lowest", "attention"] as Source[]) {
      if (config.sources.includes(source)) {
        continue;
      }
      for (const product of sensorProducts(this.hass?.states[config.entities[source]])) {
        merged.get(product.id)?.tags.add(source);
      }
    }
    return [...merged.values()];
  }

  private _formatPrice(value: number | null | undefined, currency: string | null): string {
    return formatPrice(this.hass, value, currency);
  }

  private _count(entityId: string): string {
    const entity = this.hass?.states[entityId];
    return isUnavailable(entity) ? "—" : entity!.state;
  }

  private _moreInfo(entityId: string | null | undefined): void {
    fireMoreInfo(this, entityId);
  }

  protected render() {
    const config = this._resolved();
    if (!config || !this.hass) {
      return nothing;
    }

    const missing = (["tracked", ...config.sources] as SensorKey[]).filter((key) =>
      isUnavailable(this.hass!.states[config.entities[key]]),
    );
    const deals = this._deals(config).slice(0, config.max_items);
    const targetProducts = sensorProducts(this.hass.states[config.entities.target]);
    const attentionProducts = sensorProducts(this.hass.states[config.entities.attention]);

    return html`
      <ha-card .header=${config.title || undefined}>
        ${this._renderHeader(config)}
        <div class="body">
          ${missing.length
            ? html`<ha-alert alert-type="warning">
                ${missing.length === 1
                  ? html`The PriceBuddy sensor <code>${config.entities[missing[0]]}</code> is
                      unavailable.`
                  : html`${missing.length} PriceBuddy sensors are unavailable. Check the PriceBuddy
                      integration.`}
              </ha-alert>`
            : nothing}
          ${config.show_target_alert && targetProducts.length
            ? this._renderTargetBanner(targetProducts)
            : nothing}
          ${config.show_attention_alert && attentionProducts.length
            ? this._renderAttentionBanner(attentionProducts)
            : nothing}
          ${deals.length
            ? config.layout === "grid"
              ? this._renderGrid(config, deals)
              : this._renderList(config, deals)
            : this._renderEmpty(config)}
        </div>
      </ha-card>
    `;
  }

  /** The stats under the title. ha-card draws the title as h1.card-header. */
  private _renderHeader(config: ResolvedConfig): TemplateResult | typeof nothing {
    if (!config.show_header_stats) {
      return config.title ? nothing : html`<div class="header no-title"></div>`;
    }
    return html`
      <div class="header ${config.title ? "" : "no-title"}">
        <div class="stats">
          ${STAT_ITEMS.map(({ key, icon, label }) => {
            const entityId = config.entities[key];
            const count = this._count(entityId);
            const active = key === "attention" && count !== "—" && Number(count) > 0;
            return html`<button
              class="stat ${key} ${active ? "active" : ""}"
              title=${`${count} ${label}`}
              aria-label=${`${count} ${label}. Open details.`}
              @click=${() => this._moreInfo(entityId)}
            >
              <ha-icon .icon=${icon}></ha-icon>
              <span class="count">${count}</span>
              <span class="label">${label}</span>
            </button>`;
          })}
        </div>
      </div>
    `;
  }

  private _productLinks(products: DealProduct[]): TemplateResult[] {
    return products.map(
      (product, index) =>
        html`${index ? ", " : ""}${product.product_url
          ? html`<a href=${product.product_url} target="_blank" rel="noopener noreferrer"
              >${product.title}</a
            >`
          : product.title}`,
    );
  }

  private _renderTargetBanner(products: DealProduct[]): TemplateResult {
    return html`<div class="banner target" role="status">
      <ha-icon icon="mdi:bullseye-arrow"></ha-icon>
      <div><strong>Target price reached:</strong> ${this._productLinks(products)}</div>
    </div>`;
  }

  private _renderAttentionBanner(products: DealProduct[]): TemplateResult {
    return html`<div class="banner attention" role="status">
      <ha-icon icon="mdi:alert-outline"></ha-icon>
      <div>
        <strong>${products.length === 1 ? "1 product needs" : `${products.length} products need`}
          attention:</strong>
        ${this._productLinks(products)}
      </div>
    </div>`;
  }

  private _renderEmpty(config: ResolvedConfig): TemplateResult {
    const tracked = this._count(config.entities.tracked);
    return html`<div class="empty">
      <ha-icon icon="mdi:tag-search-outline"></ha-icon>
      <div>
        No deals right now.${tracked !== "—"
          ? ` Watching ${tracked} ${tracked === "1" ? "product" : "products"}.`
          : ""}
      </div>
    </div>`;
  }

  private _renderThumb(product: DealProduct): TemplateResult {
    return html`<div class="thumb">${this._renderThumbContent(product)}</div>`;
  }

  private _imageFailed(url: string): void {
    this._failedImages = new Set(this._failedImages).add(url);
  }

  private _renderChips(deal: MergedDeal): TemplateResult {
    const { product, tags } = deal;
    const chips: TemplateResult[] = [];
    if (tags.has("target")) {
      chips.push(html`<span class="chip target"
        ><ha-icon icon="mdi:bullseye-arrow"></ha-icon>${product.target_price !== null &&
        product.target_price !== undefined
          ? `Under ${this._formatPrice(product.target_price, product.currency)}`
          : "Target reached"}</span
      >`);
    }
    if (tags.has("lowest")) {
      chips.push(html`<span class="chip lowest">Lowest ever</span>`);
    }
    if (tags.has("good")) {
      chips.push(html`<span class="chip good">Good buy</span>`);
    }
    if (tags.has("attention")) {
      chips.push(html`<span class="chip attention">Check listing</span>`);
    }
    return html`<div class="chips">${chips}</div>`;
  }

  private _renderPrice(deal: MergedDeal): TemplateResult {
    const { product } = deal;
    const price = this._formatPrice(product.price, product.currency);
    const label = product.store
      ? `${price} at ${product.store}. Open the store page.`
      : `${price}. Open the store page.`;
    return product.url
      ? html`<a
          class="price"
          href=${product.url}
          target="_blank"
          rel="noopener noreferrer"
          aria-label=${label}
          @click=${(event: Event) => event.stopPropagation()}
          >${price}</a
        >`
      : html`<span class="price">${price}</span>`;
  }

  private _renderTitle(product: DealProduct): TemplateResult {
    return product.product_url
      ? html`<a
          class="title"
          href=${product.product_url}
          target="_blank"
          rel="noopener noreferrer"
          aria-label=${`${product.title}. Open in PriceBuddy.`}
          @click=${this._onTitleClick}
          >${product.title}</a
        >`
      : html`<span class="title">${product.title}</span>`;
  }

  private _renderList(config: ResolvedConfig, deals: MergedDeal[]): TemplateResult {
    return html`<ul class="list" aria-label=${this._listLabel(config)}>
      ${deals.map(
        (deal) => html`<li
          class="row"
          @pointerdown=${(event: PointerEvent) => this._pressStart(event, deal.product)}
          @pointerup=${this._pressEnd}
          @pointerleave=${this._pressEnd}
          @pointercancel=${this._pressEnd}
          @contextmenu=${this._onContextMenu}
        >
          ${config.show_images ? this._renderThumb(deal.product) : nothing}
          <div class="info">
            ${this._renderTitle(deal.product)}
            ${config.show_store && deal.product.store
              ? html`<div class="store">${deal.product.store}</div>`
              : nothing}
            ${config.show_tags ? this._renderChips(deal) : nothing}
          </div>
          <div class="end">${this._renderPrice(deal)}</div>
          <ha-ripple></ha-ripple>
        </li>`,
      )}
    </ul>`;
  }

  private _renderGrid(config: ResolvedConfig, deals: MergedDeal[]): TemplateResult {
    return html`<ul class="grid" aria-label=${this._listLabel(config)}>
      ${deals.map(
        (deal) => html`<li
          class="tile"
          @pointerdown=${(event: PointerEvent) => this._pressStart(event, deal.product)}
          @pointerup=${this._pressEnd}
          @pointerleave=${this._pressEnd}
          @pointercancel=${this._pressEnd}
          @contextmenu=${this._onContextMenu}
        >
          ${config.show_images
            ? html`<div class="thumb">
                ${this._renderThumbContent(deal.product)}
                <div class="overlay">${this._renderPrice(deal)}</div>
              </div>`
            : html`<div class="no-image-price">${this._renderPrice(deal)}</div>`}
          <div class="tile-body">
            ${this._renderTitle(deal.product)}
            ${config.show_store && deal.product.store
              ? html`<div class="store">${deal.product.store}</div>`
              : nothing}
            ${config.show_tags ? this._renderChips(deal) : nothing}
          </div>
          <ha-ripple></ha-ripple>
        </li>`,
      )}
    </ul>`;
  }

  /** The image, or the fallback icon when the image is missing or fails. */
  private _renderThumbContent(product: DealProduct): TemplateResult {
    const image = product.image && !this._failedImages.has(product.image) ? product.image : null;
    return image
      ? html`<img
          src=${image}
          alt=""
          loading="lazy"
          referrerpolicy="no-referrer"
          @error=${() => this._imageFailed(image)}
        />`
      : html`<ha-icon class="fallback" icon="mdi:tag-outline"></ha-icon>`;
  }

  private _listLabel(config: ResolvedConfig): string {
    return config.sources.map((source) => SOURCE_NAMES[source]).join(", ");
  }

  // A long press opens the price history (more-info) of the product.

  private _pressStart(event: PointerEvent, product: DealProduct): void {
    this._longPressed = false;
    if (!product.entity_id || event.button !== 0) {
      return;
    }
    window.clearTimeout(this._pressTimer);
    this._pressTimer = window.setTimeout(() => {
      this._longPressed = true;
      this._moreInfo(product.entity_id);
    }, LONG_PRESS_MS);
  }

  private _pressEnd = (): void => {
    window.clearTimeout(this._pressTimer);
  };

  private _onContextMenu = (event: Event): void => {
    // A touch long press opens the context menu. Stop it after a long press.
    if (this._longPressed) {
      event.preventDefault();
    }
  };

  private _onTitleClick = (event: Event): void => {
    if (this._longPressed) {
      event.preventDefault();
      this._longPressed = false;
    }
  };
}

defineElement(CARD_TYPE, PricebuddyDealsCard);

registerCustomCard({
  type: CARD_TYPE,
  name: "PriceBuddy deals",
  description: "Your current PriceBuddy deals, with prices, stores and target alerts.",
  preview: true,
  documentationURL: "https://github.com/jez500/pricebuddy-homeassistant#dashboard-cards",
});

console.info(`%c PRICEBUDDY-DEALS-CARD %c ${VERSION} `, "color:#fff;background:#0f766e;font-weight:600", "color:#0f766e");
