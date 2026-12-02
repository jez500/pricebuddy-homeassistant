// Types, defaults and entity lookup that the card and the editor share.

export interface HassEntity {
  entity_id: string;
  state: string;
  attributes: Record<string, unknown>;
}

export interface HassEntityRegistryEntry {
  entity_id: string;
  platform?: string;
  translation_key?: string;
}

/** The part of the Home Assistant `hass` object that the card uses. */
export interface HomeAssistant {
  states: Record<string, HassEntity | undefined>;
  entities?: Record<string, HassEntityRegistryEntry | undefined>;
  locale?: { language?: string };
  language?: string;
  themes?: { darkMode?: boolean };
}

export type Source = "target" | "good" | "lowest" | "attention";
export type SensorKey = Source | "tracked";
export type Layout = "list" | "grid";

export interface DealsCardConfig {
  type: string;
  title?: string;
  show_header_stats?: boolean;
  sources?: Source[];
  max_items?: number;
  layout?: Layout;
  show_images?: boolean;
  show_store?: boolean;
  show_tags?: boolean;
  show_target_alert?: boolean;
  show_attention_alert?: boolean;
  pricebuddy_green?: boolean;
  entities?: Partial<Record<SensorKey, string>>;
}

export type ResolvedConfig = Required<Omit<DealsCardConfig, "entities">> & {
  entities: Record<SensorKey, string>;
};

/** One item of the `products` attribute of a PriceBuddy deal sensor. */
export interface DealProduct {
  id: number;
  title: string;
  price: number | null;
  currency: string | null;
  target_price: number | null;
  store: string | null;
  url: string | null;
  product_url: string | null;
  image: string | null;
  trend?: string | null;
  entity_id?: string | null;
}

export const CARD_TYPE = "pricebuddy-deals-card";
export const DOMAIN = "pricebuddy";
export const SOURCES: Source[] = ["target", "good", "lowest", "attention"];
export const SENSOR_KEYS: SensorKey[] = ["tracked", "good", "lowest", "target", "attention"];

export const DEFAULTS = {
  title: "Deal hunting",
  show_header_stats: true,
  sources: ["target", "good", "lowest"] as Source[],
  max_items: 8,
  layout: "list" as Layout,
  show_images: true,
  show_store: true,
  show_tags: true,
  show_target_alert: false,
  show_attention_alert: false,
  pricebuddy_green: true,
};

/** The translation key of each hub sensor. The integration sets these. */
const TRANSLATION_KEYS: Record<SensorKey, string> = {
  tracked: "products",
  good: "good_deals",
  lowest: "lowest_prices",
  target: "targets_reached",
  attention: "needs_attention",
};

/** The entity ids that the integration creates when nobody renames them. */
const DEFAULT_ENTITY_IDS: Record<SensorKey, string> = {
  tracked: "sensor.pricebuddy_tracked_products",
  good: "sensor.pricebuddy_good_deals",
  lowest: "sensor.pricebuddy_at_lowest_price",
  target: "sensor.pricebuddy_target_price_reached",
  attention: "sensor.pricebuddy_needs_attention",
};

/**
 * Find the entity id of a hub sensor.
 *
 * The order is: the card config, then the entity registry (this finds a
 * renamed sensor), then the default entity id.
 */
export function resolveEntityId(
  hass: HomeAssistant | undefined,
  key: SensorKey,
  override?: string,
): string {
  if (override) {
    return override;
  }
  const translationKey = TRANSLATION_KEYS[key];
  const found = Object.values(hass?.entities ?? {})
    .filter(
      (entry): entry is HassEntityRegistryEntry =>
        !!entry &&
        entry.platform === DOMAIN &&
        entry.translation_key === translationKey &&
        entry.entity_id.startsWith("sensor."),
    )
    .map((entry) => entry.entity_id)
    .sort();
  return found[0] ?? DEFAULT_ENTITY_IDS[key];
}

export function resolveConfig(config: DealsCardConfig, hass?: HomeAssistant): ResolvedConfig {
  const entities = {} as Record<SensorKey, string>;
  for (const key of SENSOR_KEYS) {
    entities[key] = resolveEntityId(hass, key, config.entities?.[key]);
  }
  return {
    type: config.type,
    title: config.title ?? DEFAULTS.title,
    show_header_stats: config.show_header_stats ?? DEFAULTS.show_header_stats,
    sources: config.sources?.length ? config.sources : DEFAULTS.sources,
    max_items: config.max_items ?? DEFAULTS.max_items,
    layout: config.layout ?? DEFAULTS.layout,
    show_images: config.show_images ?? DEFAULTS.show_images,
    show_store: config.show_store ?? DEFAULTS.show_store,
    show_tags: config.show_tags ?? DEFAULTS.show_tags,
    show_target_alert: config.show_target_alert ?? DEFAULTS.show_target_alert,
    show_attention_alert: config.show_attention_alert ?? DEFAULTS.show_attention_alert,
    pricebuddy_green: config.pricebuddy_green ?? DEFAULTS.pricebuddy_green,
    entities,
  };
}

/** Throw a clear error for a config that the card cannot use. */
export function validateConfig(config: DealsCardConfig): void {
  if (!config || typeof config !== "object") {
    throw new Error("Invalid configuration");
  }
  if (config.sources !== undefined) {
    if (!Array.isArray(config.sources)) {
      throw new Error("sources must be a list");
    }
    const unknown = config.sources.filter((source) => !SOURCES.includes(source));
    if (unknown.length) {
      throw new Error(`Unknown source: ${unknown.join(", ")}. Use ${SOURCES.join(", ")}.`);
    }
  }
  if (config.layout !== undefined && config.layout !== "list" && config.layout !== "grid") {
    throw new Error("layout must be list or grid");
  }
  if (
    config.max_items !== undefined &&
    (typeof config.max_items !== "number" || config.max_items < 1)
  ) {
    throw new Error("max_items must be a number of 1 or more");
  }
  if (config.entities !== undefined && typeof config.entities !== "object") {
    throw new Error("entities must be a mapping");
  }
}

/** Return the products of a deal sensor, or an empty list. */
export function sensorProducts(entity: HassEntity | undefined): DealProduct[] {
  const products = entity?.attributes?.products;
  return Array.isArray(products) ? (products as DealProduct[]) : [];
}

export function isUnavailable(entity: HassEntity | undefined): boolean {
  return !entity || entity.state === "unavailable" || entity.state === "unknown";
}
