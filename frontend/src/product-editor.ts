import { LitElement, html, nothing } from "lit";
import { property, state } from "lit/decorators.js";

import { compactConfig, defineElement, loadHaForm } from "./common";
import { DOMAIN } from "./config";
import type { HomeAssistant } from "./config";

export const PRODUCT_EDITOR_TYPE = "pricebuddy-product-card-editor";

// Keep in step with PRODUCT_DEFAULTS in product-card.ts. This module cannot
// import that file, because product-card.ts imports this one.
const DEFAULTS = {
  show_meter: true,
  show_buttons: true,
  pricebuddy_green: true,
};

const LABELS: Record<string, string> = {
  entity: "Product price sensor",
  show_meter: "Show the price range",
  show_buttons: "Show the Listings and Buy buttons",
  pricebuddy_green: "Use PriceBuddy green",
};

const HELPERS: Record<string, string> = {
  entity: "The Price sensor of a PriceBuddy product, for example sensor.headphones_price.",
  pricebuddy_green: "Turn off to use the green of your Home Assistant theme.",
};

const SCHEMA = [
  { name: "entity", selector: { entity: { domain: "sensor", integration: DOMAIN } } },
  {
    type: "grid",
    name: "",
    schema: [
      { name: "show_meter", selector: { boolean: {} } },
      { name: "show_buttons", selector: { boolean: {} } },
      { name: "pricebuddy_green", selector: { boolean: {} } },
    ],
  },
];

interface ProductEditorConfig {
  type: string;
  entity?: string;
  show_meter?: boolean;
  show_buttons?: boolean;
  pricebuddy_green?: boolean;
}

export class PricebuddyProductCardEditor extends LitElement {
  @property({ attribute: false }) public hass?: HomeAssistant;

  @state() private _config?: ProductEditorConfig;

  @state() private _ready = false;

  public setConfig(config: ProductEditorConfig): void {
    this._config = config;
  }

  connectedCallback(): void {
    super.connectedCallback();
    loadHaForm()
      .catch(() => undefined)
      .finally(() => {
        this._ready = true;
      });
  }

  protected render() {
    if (!this.hass || !this._config || !this._ready) {
      return nothing;
    }
    return html`<ha-form
      .hass=${this.hass}
      .data=${{ ...DEFAULTS, ...this._config }}
      .schema=${SCHEMA}
      .computeLabel=${(schema: { name: string }) => LABELS[schema.name] ?? schema.name}
      .computeHelper=${(schema: { name: string }) => HELPERS[schema.name]}
      @value-changed=${this._valueChanged}
    ></ha-form>`;
  }

  private _valueChanged(event: CustomEvent): void {
    event.stopPropagation();
    const config = compactConfig<ProductEditorConfig>(
      { ...event.detail.value, type: this._config?.type },
      DEFAULTS,
    );
    this._config = config;
    this.dispatchEvent(
      new CustomEvent("config-changed", { detail: { config }, bubbles: true, composed: true }),
    );
  }
}

defineElement(PRODUCT_EDITOR_TYPE, PricebuddyProductCardEditor);
