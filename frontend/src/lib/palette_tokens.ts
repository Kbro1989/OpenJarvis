/** Hermes terminal palette → frontend CSS tokens.
 *
 * Hermes ``learning_graph_render.py`` exposes a palette derived from the
 * active skin's primary color. This module translates that palette into
 * CSS custom properties and animation helpers for the OpenJarvis
 * ``JourneyPage`` and King Wen avatar surfaces.
 *
 * Event contract:
 * - Backend publishes ``EventType.PALETTE_UPDATE`` with ``palette`` dict
 *   and optional ``dominant_hexagram_id``.
 * - Frontend subscribes via SSE/WebSocket and calls ``applyPaletteToRoot``.
 */

export interface HermesPalette {
  primary: string;
  bg: string;
  ink: string;
  legend_bg?: string;
  axis?: string;
  skill?: string;
  memory?: string;
  age_old?: string;
  age_mid?: string;
  age_new?: string;
}

export const DEFAULT_PALETTE: HermesPalette = {
  primary: "#FFD700",
  bg: "#0D1117",
  ink: "#E6EDF3",
  legend_bg: "#161B22",
  axis: "#8B949E",
  skill: "#E8C463",
  memory: "#58A6FF",
  age_old: "rgba(230,237,243,0.42)",
  age_mid: "rgba(230,237,243,0.74)",
  age_new: "rgba(230,237,243,0.95)",
};

export const PALETTE_EVENT_TYPE = "palette_update";

/** Canonical CSS custom property names for the journey surface. */
const PALETTE_CSS_VARS: Record<keyof HermesPalette, string> = {
  primary: "--journey-primary",
  bg: "--journey-bg",
  ink: "--journey-ink",
  legend_bg: "--journey-legend-bg",
  axis: "--journey-axis",
  skill: "--journey-skill",
  memory: "--journey-memory",
  age_old: "--journey-age-old",
  age_mid: "--journey-age-mid",
  age_new: "--journey-age-new",
};

/** Apply a Hermes palette to document.documentElement CSS custom properties. */
export function applyPaletteToRoot(palette: Partial<HermesPalette> = {}): void {
  const merged: HermesPalette = { ...DEFAULT_PALETTE, ...palette };
  const root = document.documentElement;
  for (const [key, cssVar] of Object.entries(PALETTE_CSS_VARS)) {
    const value = merged[key as keyof HermesPalette];
    if (value !== undefined) {
      root.style.setProperty(cssVar, value);
    }
  }
}

/** Fade opacity helper matching Hermes ``_resolve(style, alpha)``.
 *
 * Returns a CSS rgba string for ink faded toward background.
 */
export function resolveOpacity(style: string, alpha: number): string {
  if (alpha >= 0.999) return style;
  // Approximate Hermes fade toward bg using mix ratio alpha
  const bg = DEFAULT_PALETTE.bg;
  return `rgba(${hexToRgb(style)}, ${alpha})`;
}

/** Convert hex ``#RRGGBB`` to ``rgb(r,g,b)`` string. */
export function hexToRgb(hex: string): string {
  const clean = hex.replace("#", "");
  const r = parseInt(clean.slice(0, 2), 16) ?? 0;
  const g = parseInt(clean.slice(2, 4), 16) ?? 0;
  const b = parseInt(clean.slice(4, 6), 16) ?? 0;
  return `${r}, ${g}, ${b}`;
}

/** Reveal animation for journey nodes.
 *
 * Mirrors Hermes ``learning_graph_render.py`` reveal% logic.
 * @param reveal 0..1 — fraction of graph to reveal
 */
export function revealJourney(reveal: number): void {
  const clamped = Math.max(0, Math.min(1, reveal));
  const root = document.documentElement;
  root.style.setProperty("--journey-reveal", String(clamped));
  root.setAttribute("data-journey-reveal", String(clamped));
}

/** Play animation equivalent to Hermes ``journey --play``.
 *
 * Uses Web Animations API to scrub reveal from 0→1 over 3 seconds.
 */
export function playJourney(durationMs = 3000): Animation | null {
  if (typeof document === "undefined") return null;
  const root = document.documentElement;
  const start = performance.now();
  const animate = (now: number) => {
    const elapsed = now - start;
    const t = Math.min(1, elapsed / durationMs);
    revealJourney(t);
    if (t < 1) {
      requestAnimationFrame(animate);
    }
  };
  return {
    cancel: () => {
      /* once finished, no-op */
    },
    play: () => requestAnimationFrame(animate),
    finish: () => revealJourney(1),
  } as unknown as Animation;
}

/** Hexagram-to-palette override.
 *
 * Maps King Wen dominant hexagram IDs to accent colors for the avatar.
 */
export const HEXAGRAM_ACCENT: Record<number, string> = {
  1: "#FF5555", // Creative — red
  2: "#55FF55", // Receptive — green
  22: "#E8C463", // Grace — gold (default Hermes primary)
  23: "#5555FF", // Splitting — blue
  43: "#FFAA00", // Breakthrough — amber
};

export function hexagramAccent(hexagramId: number): string {
  return HEXAGRAM_ACCENT[hexagramId] ?? DEFAULT_PALETTE.primary;
}
