import { css } from "lit";

/**
 * Surfaces, text, dividers and radii come from the Home Assistant theme. The
 * deal colours come from paletteStyles. The title is the h1.card-header that
 * ha-card draws, as on the built-in cards.
 */
export const cardStyles = css`
  :host {
    display: block;
  }

  ha-card {
    overflow: hidden;
    color: var(--primary-text-color);
  }

  .header {
    padding: 0 var(--pb-pad) 12px;
  }

  .header.no-title {
    padding-top: var(--pb-pad);
  }

  .stats {
    display: flex;
    flex-wrap: wrap;
    gap: 6px;
  }

  .stat {
    display: inline-flex;
    align-items: center;
    gap: 4px;
    height: 26px;
    padding: 0 10px 0 8px;
    border: none;
    border-radius: 999px;
    background: var(--secondary-background-color, rgba(127, 127, 127, 0.12));
    color: var(--primary-text-color);
    font: inherit;
    font-size: var(--ha-font-size-s, 12px);
    font-variant-numeric: tabular-nums;
    cursor: pointer;
    white-space: nowrap;
  }

  .stat ha-icon {
    --mdc-icon-size: 14px;
    color: var(--secondary-text-color);
  }

  .stat .count {
    font-weight: var(--ha-font-weight-bold, 600);
  }

  .stat .label {
    color: var(--secondary-text-color);
  }

  .stat.good ha-icon,
  .stat.lowest ha-icon {
    color: var(--pb-brand);
  }

  .stat.target ha-icon {
    color: var(--pb-alert);
  }

  .stat.attention.active {
    background: var(--pb-warn-bg);
  }

  .stat:hover {
    box-shadow: inset 0 0 0 1px var(--divider-color);
  }

  .stat.attention.active ha-icon,
  .stat.attention.active .count,
  .stat.attention.active .label {
    color: var(--pb-warn-text);
  }

  .body {
    padding: 0 var(--pb-pad) var(--pb-pad);
    min-height: 0;
    display: flex;
    flex-direction: column;
    gap: var(--pb-gap);
  }

  ha-alert {
    display: block;
  }

  /* Banners */
  .banner {
    display: flex;
    gap: 10px;
    align-items: flex-start;
    padding: 10px 12px;
    border-radius: var(--pb-tile-radius);
    font-size: var(--ha-font-size-m, 14px);
    line-height: 20px;
  }

  .banner ha-icon {
    --mdc-icon-size: 20px;
    flex: none;
  }

  .banner.target {
    background: var(--pb-alert-bg);
    color: var(--pb-alert-text);
  }

  .banner.attention {
    background: var(--pb-warn-bg);
    color: var(--pb-warn-text);
  }

  .banner strong {
    font-weight: var(--ha-font-weight-bold, 600);
  }

  .banner a {
    text-decoration: underline;
    text-underline-offset: 2px;
  }

  /* Shared product parts */
  ul {
    list-style: none;
    margin: 0;
    padding: 0;
  }

  .title {
    display: -webkit-box;
    -webkit-line-clamp: 2;
    -webkit-box-orient: vertical;
    overflow: hidden;
    font-weight: var(--ha-font-weight-medium, 500);
    line-height: 20px;
  }

  /* The title link covers the whole row or tile. */
  .title::after {
    content: "";
    position: absolute;
    inset: 0;
  }

  .store {
    color: var(--secondary-text-color);
    font-size: var(--ha-font-size-s, 12px);
    line-height: 16px;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }

  .chips {
    display: flex;
    flex-wrap: wrap;
    gap: 4px;
  }

  .chip {
    display: inline-flex;
    align-items: center;
    gap: 3px;
    height: 20px;
    padding: 0 8px;
    border-radius: 999px;
    font-size: 11px;
    font-weight: var(--ha-font-weight-medium, 500);
    line-height: 20px;
    white-space: nowrap;
    font-variant-numeric: tabular-nums;
  }

  .chip ha-icon {
    --mdc-icon-size: 12px;
  }

  .chip.good {
    background: var(--pb-good-bg);
    color: var(--pb-good-text);
  }

  .chip.lowest {
    background: var(--pb-brand);
    color: var(--pb-on-brand);
  }

  .chip.target {
    background: var(--pb-alert-bg);
    color: var(--pb-alert-text);
  }

  .chip.attention {
    background: var(--pb-warn-bg);
    color: var(--pb-warn-text);
  }

  .price {
    position: relative;
    z-index: 1;
    display: inline-flex;
    align-items: center;
    font-size: calc(var(--ha-font-size-l, 16px) * 1.25);
    font-weight: var(--ha-font-weight-bold, 600);
    font-variant-numeric: tabular-nums;
    white-space: nowrap;
    color: var(--primary-text-color);
  }

  a.price:hover {
    text-decoration: underline;
    text-underline-offset: 3px;
  }

  /* List layout */
  .list {
    display: flex;
    flex-direction: column;
  }

  .row {
    position: relative;
    display: flex;
    align-items: center;
    gap: 12px;
    padding: 10px 4px;
    border-radius: var(--pb-tile-radius);
    -webkit-tap-highlight-color: transparent;
  }

  .row + .row::before {
    content: "";
    position: absolute;
    top: 0;
    left: 4px;
    right: 4px;
    border-top: 1px solid var(--divider-color);
  }

  .row:hover {
    background: var(--secondary-background-color, rgba(127, 127, 127, 0.08));
  }

  .info {
    flex: 1 1 auto;
    min-width: 0;
    display: flex;
    flex-direction: column;
    gap: 4px;
  }

  .row .end {
    flex: none;
    display: flex;
    flex-direction: column;
    align-items: flex-end;
    gap: 2px;
  }

  /* Grid layout */
  .grid {
    display: grid;
    grid-template-columns: repeat(auto-fill, minmax(150px, 1fr));
    gap: var(--pb-gap);
  }

  .tile {
    position: relative;
    display: flex;
    flex-direction: column;
    border-radius: var(--pb-tile-radius);
    box-shadow: inset 0 0 0 1px var(--divider-color);
    overflow: hidden;
    background: var(--card-background-color);
  }

  .tile:hover {
    box-shadow: inset 0 0 0 1px var(--secondary-text-color);
  }

  .tile .thumb {
    width: 100%;
    height: auto;
    aspect-ratio: 1 / 1;
    border-radius: 0;
    box-shadow: none;
    position: relative;
  }

  .tile .thumb img {
    padding: 12px;
  }

  .tile .thumb .fallback {
    --mdc-icon-size: 40px;
  }

  .tile .overlay {
    position: absolute;
    left: 0;
    right: 0;
    bottom: 0;
    padding: 24px 10px 8px;
    background: linear-gradient(to top, rgba(0, 0, 0, 0.62), rgba(0, 0, 0, 0));
    display: flex;
    justify-content: flex-end;
  }

  .tile .overlay .price {
    color: #ffffff;
  }

  .tile .no-image-price {
    padding: 10px 10px 0;
  }

  .tile .tile-body {
    padding: 10px;
    display: flex;
    flex-direction: column;
    gap: 4px;
  }

  .empty {
    display: flex;
    flex-direction: column;
    align-items: center;
    gap: 8px;
    padding: 16px 8px 8px;
    color: var(--secondary-text-color);
    text-align: center;
  }

  .empty ha-icon {
    --mdc-icon-size: 32px;
    color: var(--pb-brand);
  }

  @media (prefers-reduced-motion: no-preference) {
    .row,
    .tile,
    .stat {
      transition:
        background-color 120ms ease,
        box-shadow 120ms ease;
    }
  }
`;
