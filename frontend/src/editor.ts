import { LitElement, html, nothing } from "lit";
import { property, state } from "lit/decorators.js";

import { compactConfig, defineElement, loadHaForm } from "./common";
import { DEFAULTS, DOMAIN, SENSOR_KEYS } from "./config";
import type { DealsCardConfig, HomeAssistant } from "./config";

export const EDITOR_TYPE = "pricebuddy-deals-card-editor";

const LABELS: Record<string, string> = {
  title: "Title",
  layout: "Layout",
  sources: "Deals to show (in this order)",
  max_items: "Maximum products",
  show_header_stats: "Show header stats",
  show_images: "Show images",
  show_store: "Show store",
  show_tags: "Show tags",
  show_target_alert: "Show the target price alert",
  show_attention_alert: "Show the attention warning",
  pricebuddy_green: "Use PriceBuddy green",
  entities: "Sensors",
  tracked: "Tracked products sensor",
  good: "Good deals sensor",
  lowest: "At lowest price sensor",
  target: "Target price reached sensor",
  attention: "Needs attention sensor",
};

const HELPERS: Record<string, string> = {
  sources: "A product that is in more than one list shows once, with every tag that applies.",
  entities: "Leave empty to find the PriceBuddy sensors automatically.",
  show_attention_alert: "Lists products with a failed check or an unusual price.",
  pricebuddy_green: "Turn off to use the green of your Home Assistant theme.",
};

const SENSOR_SELECTOR = { entity: { domain: "sensor", integration: DOMAIN } };

const SCHEMA = [
  { name: "title", selector: { text: {} } },
  {
    type: "grid",
    name: "",
    schema: [
      {
        name: "layout",
        selector: {
          select: {
            mode: "dropdown",
            options: [
              { value: "list", label: "List" },
              { value: "grid", label: "Image grid" },
            ],
          },
        },
      },
      { name: "max_items", selector: { number: { min: 1, max: 20, mode: "box" } } },
    ],
  },
  {
    name: "sources",
    selector: {
      select: {
        multiple: true,
        reorder: true,
        mode: "list",
        options: [
          { value: "target", label: "Target price reached" },
          { value: "good", label: "Good to buy" },
          { value: "lowest", label: "At lowest price" },
          { value: "attention", label: "Needs attention" },
        ],
      },
    },
  },
  {
    type: "grid",
    name: "",
    schema: [
      { name: "show_header_stats", selector: { boolean: {} } },
      { name: "show_images", selector: { boolean: {} } },
      { name: "show_store", selector: { boolean: {} } },
      { name: "show_tags", selector: { boolean: {} } },
      { name: "show_target_alert", selector: { boolean: {} } },
      { name: "show_attention_alert", selector: { boolean: {} } },
      { name: "pricebuddy_green", selector: { boolean: {} } },
    ],
  },
  {
    type: "expandable",
    name: "entities",
    title: "Sensors",
    icon: "mdi:tune-variant",
    schema: SENSOR_KEYS.map((key) => ({ name: key, selector: SENSOR_SELECTOR })),
  },
];

export class PricebuddyDealsCardEditor extends LitElement {
  @property({ attribute: false }) public hass?: HomeAssistant;

  @state() private _config?: DealsCardConfig;

  @state() private _ready = false;

  public setConfig(config: DealsCardConfig): void {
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
    const data = { ...DEFAULTS, ...this._config, entities: this._config.entities ?? {} };
    return html`
      <ha-form
        .hass=${this.hass}
        .data=${data}
        .schema=${SCHEMA}
        .computeLabel=${(schema: { name: string }) => LABELS[schema.name] ?? schema.name}
        .computeHelper=${(schema: { name: string }) => HELPERS[schema.name]}
        @value-changed=${this._valueChanged}
      ></ha-form>
    `;
  }

  private _valueChanged(event: CustomEvent): void {
    event.stopPropagation();
    const config = compactConfig<DealsCardConfig>(
      { ...event.detail.value, type: this._config?.type },
      DEFAULTS,
    );
    this._config = config;
    this.dispatchEvent(
      new CustomEvent("config-changed", { detail: { config }, bubbles: true, composed: true }),
    );
  }
}

defineElement(EDITOR_TYPE, PricebuddyDealsCardEditor);
