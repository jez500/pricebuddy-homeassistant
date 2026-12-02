// Helpers that both cards and both editors use.

import type { HomeAssistant } from "./config";

export function language(hass?: HomeAssistant): string {
  return hass?.locale?.language || hass?.language || navigator.language || "en";
}

/** Format a price in its currency. Return "—" for an unknown price. */
export function formatPrice(
  hass: HomeAssistant | undefined,
  value: number | null | undefined,
  currency: string | null | undefined,
): string {
  if (value === null || value === undefined || Number.isNaN(Number(value))) {
    return "—";
  }
  const lang = language(hass);
  if (currency) {
    try {
      return new Intl.NumberFormat(lang, { style: "currency", currency }).format(value);
    } catch {
      // An unknown currency code falls through to a plain number.
    }
  }
  return new Intl.NumberFormat(lang, {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  }).format(value);
}

/** Return a time such as "3 hours ago" in the language of Home Assistant. */
export function relativeTime(hass: HomeAssistant | undefined, iso: string | undefined): string | null {
  if (!iso) {
    return null;
  }
  const time = Date.parse(iso);
  if (Number.isNaN(time)) {
    return null;
  }
  const seconds = Math.round((time - Date.now()) / 1000);
  const units: [Intl.RelativeTimeFormatUnit, number][] = [
    ["day", 86400],
    ["hour", 3600],
    ["minute", 60],
  ];
  const format = new Intl.RelativeTimeFormat(language(hass), { numeric: "auto" });
  for (const [unit, size] of units) {
    if (Math.abs(seconds) >= size) {
      return format.format(Math.round(seconds / size), unit);
    }
  }
  return format.format(0, "minute");
}

/** Open the more-info dialog of an entity. */
export function fireMoreInfo(node: HTMLElement, entityId: string | null | undefined): void {
  if (!entityId) {
    return;
  }
  node.dispatchEvent(
    new CustomEvent("hass-more-info", { detail: { entityId }, bubbles: true, composed: true }),
  );
}

/**
 * Home Assistant loads ha-form only when a built-in editor needs it. Open
 * the editor of a built-in card once, so ha-form and the entity picker exist.
 */
export async function loadHaForm(): Promise<void> {
  if (customElements.get("ha-form") && customElements.get("ha-entity-picker")) {
    return;
  }
  const loader = (window as unknown as { loadCardHelpers?: () => Promise<any> }).loadCardHelpers;
  if (!loader) {
    return;
  }
  const helpers = await loader();
  const card = await helpers.createCardElement({ type: "entities", entities: [] });
  await card?.constructor?.getConfigElement?.();
}

/** Remove values that equal the defaults, so the YAML stays short. */
export function compactConfig<T>(config: Record<string, any>, defaults: Record<string, unknown>): T {
  const result: Record<string, any> = {};
  for (const [key, value] of Object.entries(config)) {
    if (value === undefined || value === null || value === "") {
      continue;
    }
    const fallback = defaults[key];
    if (fallback !== undefined && JSON.stringify(fallback) === JSON.stringify(value)) {
      continue;
    }
    if (key === "entities" && typeof value === "object") {
      const entities = Object.fromEntries(
        Object.entries(value as Record<string, string>).filter(([, id]) => !!id),
      );
      if (Object.keys(entities).length) {
        result.entities = entities;
      }
      continue;
    }
    result[key] = value;
  }
  return result as T;
}

export interface CustomCardEntry {
  type: string;
  name: string;
  description: string;
  preview?: boolean;
  documentationURL?: string;
}

/**
 * The element that tells us the Home Assistant frontend has finished its
 * start. The app bundle defines it after it installs its own custom element
 * registry (a scoped registry polyfill). That polyfill replaces
 * window.customElements and cannot see elements defined before it.
 */
const HA_READY_ELEMENT = "home-assistant";
const READY_POLL_MS = 50;
// Outside Home Assistant (a test page, for example) the ready element never
// comes. After this time, define the elements anyway.
const READY_TIMEOUT_MS = 10_000;

let haReady: Promise<void> | undefined;

/**
 * Wait until the Home Assistant frontend has its final element registry.
 *
 * Home Assistant loads integration modules in parallel with its app bundle.
 * If this module runs first, a define call goes into the native registry,
 * which the app then replaces. Lovelace then cannot find the cards.
 */
export function whenHaReady(): Promise<void> {
  haReady ??= new Promise<void>((resolve) => {
    const started = Date.now();
    const check = (): void => {
      if (
        window.customElements.get(HA_READY_ELEMENT) ||
        Date.now() - started >= READY_TIMEOUT_MS
      ) {
        resolve();
        return;
      }
      window.setTimeout(check, READY_POLL_MS);
    };
    check();
  });
  return haReady;
}

/**
 * Define a custom element in the registry that Home Assistant uses.
 *
 * Read window.customElements at define time, not at module load, because
 * Home Assistant can replace it in between.
 */
export function defineElement(name: string, constructor: CustomElementConstructor): void {
  void whenHaReady().then(() => {
    const registry = window.customElements;
    if (registry.get(name)) {
      return;
    }
    try {
      registry.define(name, constructor);
    } catch (error) {
      console.warn(`PriceBuddy: cannot define ${name}`, error);
    }
  });
}

/**
 * Add a card to the card picker of Home Assistant. This waits for the same
 * signal as defineElement, so the picker never lists an undefined card.
 */
export function registerCustomCard(entry: CustomCardEntry): void {
  void whenHaReady().then(() => addToCardPicker(entry));
}

function addToCardPicker(entry: CustomCardEntry): void {
  const registry = window as unknown as { customCards?: CustomCardEntry[] };
  registry.customCards = registry.customCards || [];
  if (!registry.customCards.some((card) => card.type === entry.type)) {
    registry.customCards.push(entry);
  }
}
