<!--
  ComparePanel: compact, inline A vs B comparison that reads and writes the same
  shared `first` / `second` state as Figure 1, so every copy stays in sync.

  Props
    cities        full city array
    first, second bindable city ids (slot A, slot B)
    recent        0 | 1 | null: slot that was just changed (briefly highlighted)
    nonce         bump to replay the highlight
    onOpen()      jump to the full comparison (Figure 1)
    onClose()     hide this panel
-->
<script>
  import { Tween } from 'svelte/motion';
  import { cubicOut } from 'svelte/easing';
  import { format } from 'd3';
  import { showTip, hideTip } from './tip.svelte.js';
  import { C } from './palette.js';
  import { reducedMotion } from './reveal.js';

  let { cities = [], first = $bindable(), second = $bindable(), recent = null, nonce = 0, onOpen = () => {}, onClose = () => {} } = $props();

  const f1 = format('.1f'), money = format(',.0f');
  const a = $derived(cities.find(d => d.id === first));
  const b = $derived(cities.find(d => d.id === second));
  const both = $derived(a && b);

  const MEASURES = [
    { k: 'rent', field: 'rent_burden', title: 'Renting', sub: 'Rent ÷ monthly salary', unit: '%', col: [C.rent, C.rentSoft] },
    { k: 'buy', field: 'purchase_multiple', title: 'Buying', sub: '90 m² price ÷ annual salary', unit: '×', col: [C.buy, C.buySoft] }
  ];
  const val = (d, f) => d?.[f] ?? 0;
  // Each measure is scaled to its own larger value (+12% headroom for the label).
  const targets = $derived(MEASURES.flatMap(m => {
    const top = Math.max(val(a, m.field), val(b, m.field)) * 1.12 || 1;
    return [val(a, m.field), val(b, m.field)].flatMap(v => [v / top * 100, v]);
  }));
  const tw = Tween.of(() => targets, { duration: reducedMotion() ? 0 : 650, easing: cubicOut });

  const ratio = $derived(both && a.purchase_multiple && b.purchase_multiple
    ? Math.max(a.purchase_multiple, b.purchase_multiple) / Math.min(a.purchase_multiple, b.purchase_multiple) : null);
  const pricier = $derived(both ? (a.purchase_multiple >= b.purchase_multiple ? a : b) : null);
  const cheaper = $derived(pricier === a ? b : a);

  function swap() { [first, second] = [second, first]; }
  function tip(e, d, m) {
    showTip(e, `${d.city}, ${d.country}`, m.k === 'rent'
      ? [`Rent <b>${f1(d.rent_burden)}%</b> of monthly salary`, `Rent US$${money(d.rent_c)} · salary US$${money(d.salary)}`]
      : [`Price <b>${f1(d.purchase_multiple)}×</b> annual salary`, `US$${money(d.price_m2_c)}/m² × 90 m²`]);
  }
</script>

<section class="cmp" aria-label="City comparison">
  <header>
    <div class="who">
      {#each [a, b] as d, i}
        {#if i}<span class="cv">vs</span>{/if}
        {#key recent === i ? nonce : -1}
          <span class="city" class:flash={recent === i && nonce > 0}>
            <i class="chip" class:b={i}>{i ? 'B' : 'A'}</i>
            <b>{d?.city ?? '—'}</b><span class="ctry">{d?.country ?? ''}</span>
          </span>
        {/key}
      {/each}
    </div>
    <div class="acts">
      <button type="button" class="icon" onclick={swap} aria-label="Swap city A and city B" title="Swap A and B">
        <svg viewBox="0 0 16 16" aria-hidden="true"><path d="M4 5h9m0 0-2.5-2.5M13 5l-2.5 2.5M12 11H3m0 0 2.5-2.5M3 11l2.5 2.5"/></svg>
        <span>Swap</span>
      </button>
      <button type="button" class="icon" onclick={onClose} aria-label="Close comparison" title="Close">
        <svg viewBox="0 0 16 16" aria-hidden="true"><path d="M4 4l8 8M12 4l-8 8"/></svg>
      </button>
    </div>
  </header>

  <div class="cols">
    {#each MEASURES as m, mi}
      <div class="m">
        <div class="mh"><span class="tag {m.k}">{m.title}</span><span class="unit">{m.sub}</span></div>
        {#each [a, b] as d, i}
          {@const w = tw.current[mi * 4 + i * 2]}
          {@const v = tw.current[mi * 4 + i * 2 + 1]}
          <div class="br" role="img" aria-label={d ? `${m.title}, ${d.city}: ${d[m.field] != null ? f1(d[m.field]) + m.unit : 'no data'}` : `${m.title}: no city`}
            onpointermove={e => d && tip(e, d, m)} onpointerleave={hideTip}>
            <span class="nm">{d?.city ?? '—'}</span>
            <span class="track"><i style:width={`${Math.max(0.6, w)}%`} style:background={m.col[i]}></i></span>
            <b class="v">{d?.[m.field] != null ? `${f1(v)}${m.unit}` : '—'}</b>
          </div>
        {/each}
      </div>
    {/each}
  </div>

  <footer>
    <p class="ins" aria-live="polite">
      {#if !both}Pick two cities to compare.
      {:else if a.id === b.id}A and B are the same city. Pick another.
      {:else if ratio}<span class="big">{f1(ratio)}×</span> Buying in <strong>{pricier.city}</strong> costs {f1(ratio)}× as much as in {cheaper.city}, relative to salary.
      {/if}
    </p>
    <button type="button" class="open" onclick={onOpen}>Open full comparison <span aria-hidden="true">↑</span></button>
  </footer>
</section>

<style>
  .cmp { background: #fff; border: 1px solid #eaecf0; border-radius: 16px; padding: 16px 20px 14px;
    box-shadow: 0 1px 2px rgba(16, 24, 40, .04), 0 12px 32px -16px rgba(16, 24, 40, .14); }
  header { display: flex; justify-content: space-between; align-items: center; gap: 12px; flex-wrap: wrap; padding-bottom: 12px; border-bottom: 1px solid #f0f2f5; }
  .who { display: flex; align-items: center; gap: 10px; flex-wrap: wrap; min-width: 0; }
  .city { display: inline-flex; align-items: baseline; gap: 7px; padding: 3px 8px 3px 3px; border-radius: 999px; }
  .city.flash { animation: flash 1.2s ease-out; }
  @keyframes flash { 0% { background: #e8efff; box-shadow: 0 0 0 3px rgba(47, 107, 255, .18); } 100% { background: transparent; box-shadow: 0 0 0 0 transparent; } }
  .chip { align-self: center; display: inline-grid; place-items: center; width: 20px; height: 20px; border-radius: 6px; font-style: normal;
    font-size: 11px; font-weight: 650; background: #0b1220; color: #fff; }
  .chip.b { background: #eaecf0; color: #344054; }
  .city b { font-size: 15px; font-weight: 650; letter-spacing: -0.02em; }
  .ctry { font-size: 12.5px; color: #98a2b3; }
  .cv { font-size: 12px; color: #98a2b3; }
  .acts { display: flex; gap: 6px; }
  .icon { display: inline-flex; align-items: center; gap: 6px; height: 32px; min-width: 32px; justify-content: center; padding: 0 10px; border: 1px solid #eaecf0;
    border-radius: 8px; background: #fff; font-size: 12.5px; font-weight: 550; color: #344054; cursor: pointer; transition: background .15s, border-color .15s; }
  .icon:hover { background: #f8fafc; border-color: #d0d5dd; }
  .icon svg { width: 14px; height: 14px; fill: none; stroke: currentColor; stroke-width: 1.6; stroke-linecap: round; stroke-linejoin: round; }

  .cols { display: grid; grid-template-columns: 1fr 1fr; gap: 12px 28px; padding: 14px 0 6px; }
  .mh { display: flex; align-items: center; gap: 8px; margin-bottom: 8px; }
  .tag { font-size: 11.5px; font-weight: 600; padding: 2px 8px; border-radius: 999px; }
  .tag.rent { background: #e8efff; color: #2f6bff; }
  .tag.buy { background: #fff0ea; color: #d9431a; }
  .unit { font-size: 12px; color: #98a2b3; }
  .br { display: grid; grid-template-columns: minmax(64px, 104px) minmax(0, 1fr) 54px; align-items: center; gap: 10px; height: 30px; border-radius: 6px; cursor: default; }
  .br:hover .track i { filter: brightness(.94); }
  .nm { font-size: 13px; font-weight: 550; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .track { height: 18px; background: #f5f6f8; border-radius: 5px; overflow: hidden; }
  .track i { display: block; height: 100%; border-radius: 5px; }
  .v { font-size: 13.5px; font-weight: 650; text-align: right; font-variant-numeric: tabular-nums; }

  footer { display: flex; justify-content: space-between; align-items: center; gap: 10px 16px; flex-wrap: wrap; padding-top: 10px; border-top: 1px solid #f0f2f5; margin-top: 6px; }
  .ins { margin: 0; font-size: 13.5px; color: #475467; display: flex; align-items: baseline; gap: 8px; flex-wrap: wrap; }
  .ins strong { color: #0b1220; font-weight: 600; }
  .big { font-size: 20px; font-weight: 700; letter-spacing: -0.03em; color: #d9431a; font-variant-numeric: tabular-nums; }
  .open { border: 0; background: none; padding: 4px 0; font-size: 13px; font-weight: 550; color: #2f6bff; cursor: pointer; white-space: nowrap; }
  .open:hover { text-decoration: underline; text-underline-offset: 3px; }

  @media (max-width: 720px) {
    .cmp { padding: 14px 14px 12px; }
    .cols { grid-template-columns: 1fr; }
    .icon span { display: none; }
  }
  @media (prefers-reduced-motion: reduce) { .city.flash { animation: none; } }
</style>
