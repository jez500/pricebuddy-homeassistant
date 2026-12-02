import { css } from "lit";

/**
 * PriceBuddy deal colours, from PriceBuddy's DESIGN.md. Teal is a good price,
 * violet is the user's alert (the target price), amber is system health and
 * rose is a bad price. A theme can override each colour with the matching
 * --pricebuddy-* variable.
 *
 * With `pricebuddy_green: false` the card sets the `ha-green` attribute. The
 * good-price colours then come from the Home Assistant --green-color.
 */
export const paletteStyles = css`
  :host {
    --pb-brand: var(--pricebuddy-brand, #0f766e);
    --pb-on-brand: var(--pricebuddy-on-brand, #ffffff);
    --pb-good-bg: var(--pricebuddy-good-bg, #ccfbf1);
    --pb-good-text: var(--pricebuddy-good-text, #115e59);
    --pb-alert: var(--pricebuddy-alert, #7c3aed);
    --pb-alert-bg: var(--pricebuddy-alert-bg, #ede9fe);
    --pb-alert-text: var(--pricebuddy-alert-text, #5b21b6);
    --pb-warn: var(--pricebuddy-warn, #d97706);
    --pb-warn-bg: var(--pricebuddy-warn-bg, #fef3c7);
    --pb-warn-text: var(--pricebuddy-warn-text, #92400e);
    --pb-bad: var(--pricebuddy-bad, #be123c);
    --pb-on-bad: var(--pricebuddy-on-bad, #ffffff);
    --pb-bad-bg: var(--pricebuddy-bad-bg, #ffe4e6);
    --pb-bad-text: var(--pricebuddy-bad-text, #9f1239);

    --pb-radius: var(--ha-card-border-radius, 12px);
    --pb-tile-radius: 10px;
    --pb-gap: var(--ha-space-3, 12px);
    --pb-pad: var(--ha-space-4, 16px);
    --pb-neutral-bg: var(--secondary-background-color, rgba(127, 127, 127, 0.12));
  }

  :host([dark]) {
    --pb-brand: var(--pricebuddy-brand, #2dd4bf);
    --pb-on-brand: var(--pricebuddy-on-brand, #042f2e);
    --pb-good-bg: var(--pricebuddy-good-bg, #042f2e);
    --pb-good-text: var(--pricebuddy-good-text, #5eead4);
    --pb-alert: var(--pricebuddy-alert, #a78bfa);
    --pb-alert-bg: var(--pricebuddy-alert-bg, #2e1065);
    --pb-alert-text: var(--pricebuddy-alert-text, #c4b5fd);
    --pb-warn: var(--pricebuddy-warn, #fbbf24);
    --pb-warn-bg: var(--pricebuddy-warn-bg, #451a03);
    --pb-warn-text: var(--pricebuddy-warn-text, #fcd34d);
    --pb-bad: var(--pricebuddy-bad, #fb7185);
    --pb-on-bad: var(--pricebuddy-on-bad, #4c0519);
    --pb-bad-bg: var(--pricebuddy-bad-bg, #4c0519);
    --pb-bad-text: var(--pricebuddy-bad-text, #fda4af);
  }

  /* After the dark block, so it wins in both modes. */
  :host([ha-green]) {
    --pb-brand: var(--green-color, #4caf50);
    --pb-on-brand: var(--text-primary-color, #ffffff);
    --pb-good-bg: color-mix(in srgb, var(--green-color, #4caf50) 20%, transparent);
    --pb-good-text: var(--green-color, #4caf50);
  }

  a {
    color: inherit;
    text-decoration: none;
  }

  a:focus-visible,
  button:focus-visible {
    outline: 2px solid var(--pb-brand);
    outline-offset: 2px;
    border-radius: 6px;
  }

  .thumb {
    flex: none;
    width: 56px;
    height: 56px;
    border-radius: var(--pb-tile-radius);
    background: #ffffff;
    box-shadow: inset 0 0 0 1px var(--divider-color);
    display: flex;
    align-items: center;
    justify-content: center;
    overflow: hidden;
  }

  .thumb img {
    width: 100%;
    height: 100%;
    object-fit: contain;
    padding: 4px;
    box-sizing: border-box;
  }

  .fallback {
    color: #98a2b3;
    --mdc-icon-size: 24px;
  }
`;
