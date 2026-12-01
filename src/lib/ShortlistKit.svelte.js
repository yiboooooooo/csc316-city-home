// Shared helpers for the shortlist views (RentRanking, RentPeers, CentreOutside).
// - motion: live prefers-reduced-motion flag; every animation below drops to 0 ms when it is set.
// - tweened(fn): a Tween that follows fn() and interpolates nested objects/arrays with d3.interpolate,
//   so a whole keyed layout ({ y: { [id]: px }, dmax }) can glide at once. Keys new in the target
//   appear at their final value (rows fade in instead of flying from nowhere).
import { Tween } from 'svelte/motion';
import { cubicOut } from 'svelte/easing';
import { untrack } from 'svelte';
import { interpolate } from 'd3';

const mq = typeof window !== 'undefined' && window.matchMedia ? window.matchMedia('(prefers-reduced-motion: reduce)') : null;
export const motion = $state({ reduce: mq?.matches ?? false });
mq?.addEventListener?.('change', e => { motion.reduce = e.matches; });

export const ms = (n = 520) => (motion.reduce ? 0 : n);

/** Call during component init. */
// d3's object/array interpolators mutate and return one shared instance each frame; Svelte's state
// needs a new identity to notice the change, so copy the top level (nested values are read through it).
function fresh(a, b) {
  const f = interpolate(a, b);
  return t => { const v = f(t); return Array.isArray(v) ? v.slice() : v && typeof v === 'object' ? { ...v } : v; };
}

export function tweened(fn, duration = 520) {
  const t = new Tween(fn(), { easing: cubicOut, interpolate: fresh });
  $effect.pre(() => {
    const v = fn();
    untrack(() => t.set(v, { duration: ms(duration) }));
  });
  return t;
}

/** Pointer position in the SVG's own user units (works when the SVG is scaled or scrolled). */
export function toSvg(svg, e) {
  const m = svg?.getScreenCTM?.();
  if (!m) return [0, 0];
  const p = new DOMPoint(e.clientX, e.clientY).matrixTransform(m.inverse());
  return [p.x, p.y];
}

/** Push label positions apart (items need .y; writes .ly) while keeping them inside [lo, hi]. */
export function spread(items, gap, lo, hi) {
  const s = [...items].sort((a, b) => a.y - b.y);
  s.forEach((d, i) => { d.ly = Math.max(d.y, lo, i ? s[i - 1].ly + gap : -Infinity); });
  for (let i = s.length - 1; i >= 0; i--) {
    const cap = i === s.length - 1 ? hi : s[i + 1].ly - gap;
    if (s[i].ly > cap) s[i].ly = cap;
  }
  return items;
}

export const short = (s, n) => (s.length > n ? s.slice(0, n - 1) + '…' : s);
export const clamp = (v, a, b) => Math.max(a, Math.min(b, v));

/** Shared keyboard map for list navigation. Returns a step (±Infinity for Home/End) or null. */
export function navStep(key, page) {
  return { ArrowDown: 1, ArrowUp: -1, PageDown: page, PageUp: -page, Home: -Infinity, End: Infinity }[key] ?? null;
}
