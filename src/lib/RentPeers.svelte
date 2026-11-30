<!--
  RentPeers: among cities whose rent burden is close to the focus city's, how different are home prices?
  Rule (from docs/TEAM_HANDOFF.md): eligible = complete rent burden and purchase multiple (901 cities);
  exclude the focus city; keep cities within ±tolerance percentage points of its rent burden; sort by absolute
  difference, ties by id; show up to six. Aligned rows keep each city's identity across two columns:
    left  = signed rent-burden difference from the focus city (narrow, centred on zero)
    right = purchase multiple on its own zero-based scale, with a reference line at the focus city.
  Hover a row for details; click a peer to make it the new focus city. Props: cities, focusId (bindable).
-->
<script>
  import { scaleLinear, max, min, format } from 'd3';
  import { showTip, hideTip } from './tip.svelte.js';
  import { C } from './palette.js';
  import './views.css';
  let { cities = [], focusId = $bindable() } = $props();

  const f1 = format('.1f'), f0 = format(',.0f');
  const MAXN = 6, ROW_H = 44, W = 720;
  const L0 = 200, L1 = 330, R0 = 380, R1 = 660;   // column extents
  let tol = $state(5);
  let hovered = $state(null);

  const eligible = $derived(cities.filter(d => d.rent_burden != null && d.purchase_multiple != null));
  const focus = $derived(eligible.find(d => d.id === focusId));
  const within = $derived(focus ? eligible.filter(d => d.id !== focus.id && Math.abs(d.rent_burden - focus.rent_burden) <= tol)
    .sort((a, b) => Math.abs(a.rent_burden - focus.rent_burden) - Math.abs(b.rent_burden - focus.rent_burden) || a.id.localeCompare(b.id)) : []);
  const peers = $derived(within.slice(0, MAXN));
  const rows = $derived(focus ? [focus, ...peers] : []);
  const dx = $derived(scaleLinear().domain([-tol, tol]).range([L0, L1]));
  const bx = $derived(scaleLinear().domain([0, max(rows, d => d.purchase_multiple) || 10]).nice().range([R0, R1]));
  const H = $derived(rows.length * ROW_H + 64);
  const lo = $derived(min(rows, d => d.purchase_multiple)), hi = $derived(max(rows, d => d.purchase_multiple));

  function rowTip(e, d, sel) {
    hovered = d.id;
    const diff = d.rent_burden - focus.rent_burden, rel = d.purchase_multiple / focus.purchase_multiple;
    showTip(e, `${d.city}, ${d.country}`, [
      `Rent <b>${f1(d.rent_burden)}%</b>${sel ? ' (reference)' : ` · ${diff >= 0 ? '+' : '−'}${f1(Math.abs(diff))} pts vs ${focus.city}`}`,
      `Buying <b>${f1(d.purchase_multiple)}×</b> salary${sel ? '' : ` · ${f1(rel)}× ${focus.city}'s`}`,
      `Salary US$${f0(d.salary)}/month`, ...(sel ? [] : ['Click to make this the reference'])]);
  }
  function key(e, d) { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); focusId = d.id; } }
  const short = (s, n) => s.length > n ? s.slice(0, n - 1) + '…' : s;
</script>

<article class="vw" aria-labelledby="rp-title">
  <div class="vw-head">
    <div>
      <span class="vw-kicker buy">Rent twins</span>
      <h3 id="rp-title">Same rent burden. What does buying cost?</h3>
      <p>The {MAXN} cities closest to {focus?.city ?? 'this city'} on rent, and their home prices.</p>
    </div>
    <label class="vw-range" for="rp-tol">Rent within ±{tol} pts
      <input id="rp-tol" type="range" min="1" max="10" step="1" bind:value={tol}>
    </label>
  </div>

  {#if !focus}
    <p class="vw-note">No purchase price for this city. Pick another.</p>
  {:else}
  <div class="vw-grid">
    <div>
      <svg viewBox={`0 0 ${W} ${H}`} role="img" aria-label={`${focus.city} and ${peers.length} cities with similar rent burdens, with their purchase multiples`}
        onpointerleave={() => { hovered = null; hideTip(); }}>
        <text x={(L0 + L1) / 2} y="12" text-anchor="middle" class="vw-axis">Rent vs {short(focus.city, 14)} (pts)</text>
        <text x={(R0 + R1) / 2} y="12" text-anchor="middle" class="vw-axis">Price ÷ annual salary</text>
        {#each bx.ticks(5) as tk}<line x1={bx(tk)} x2={bx(tk)} y1="24" y2={H - 36} class="vw-grid-line"/><text x={bx(tk)} y={H - 18} text-anchor="middle" class="vw-tick">{tk}×</text>{/each}
        {#each [-tol, 0, tol] as tk}<text x={dx(tk)} y={H - 18} text-anchor="middle" class="vw-tick">{tk > 0 ? '+' : ''}{tk}</text>{/each}
        <line x1={dx(0)} x2={dx(0)} y1="24" y2={H - 36} stroke={C.line} stroke-width="1.5"/>
        <line x1={bx(focus.purchase_multiple)} x2={bx(focus.purchase_multiple)} y1="24" y2={H - 36} stroke={C.ink} stroke-dasharray="3 4" opacity=".5"/>
        {#each rows as d, i (d.id)}
          {@const y = 46 + i * ROW_H}
          {@const sel = i === 0}
          {@const diff = d.rent_burden - focus.rent_burden}
          <!-- svelte-ignore a11y_no_noninteractive_tabindex -->
          <g class="vw-row" role="button" tabindex={sel ? -1 : 0} aria-label={sel ? `${d.city}, reference city` : `${d.city}: rent ${f1(d.rent_burden)}%, buying ${f1(d.purchase_multiple)}×`}
            onclick={() => { if (!sel) focusId = d.id; }} onkeydown={e => !sel && key(e, d)} onpointermove={e => rowTip(e, d, sel)}>
            <rect class="vw-hl" x="0" y={y - ROW_H / 2 + 2} width={W} height={ROW_H - 4} rx="10" fill={sel ? C.hl : hovered === d.id ? C.surface : 'transparent'}/>
            <text x="12" y={y - 2} class="vw-name" font-weight={sel ? 650 : 500}>{short(d.city, 18)}</text>
            <text x="12" y={y + 14} class="vw-sub">{short(d.country, 14)} · {f1(d.rent_burden)}%</text>
            <circle cx={dx(diff)} cy={y} r={sel ? 6.5 : 5.5} fill={sel ? C.ink : C.rent}/>
            <rect x={R0} y={y - 10} width={Math.max(2, bx(d.purchase_multiple) - R0)} height="20" rx="5" fill={sel ? C.ink : C.buy} opacity={sel || hovered === d.id || !hovered ? 1 : .55}/>
            <text x={bx(d.purchase_multiple) + 8} y={y + 4.5} class="vw-val">{f1(d.purchase_multiple)}×</text>
          </g>
        {/each}
      </svg>
      <p class="vw-note">{within.length} {within.length === 1 ? 'city' : 'cities'} within ±{tol} pts{within.length > MAXN ? `; showing the ${MAXN} closest` : ''}. Click one to re-centre.</p>
    </div>

    <aside class="vw-aside" aria-live="polite">
      {#if peers.length}
        <span class="vw-over">Price gap among rent twins</span>
        <div class="big">{f1(hi / lo)}<small>×</small></div>
        <p>Buying ranges from <strong>{f1(lo)}×</strong> to <strong>{f1(hi)}×</strong> salary, despite near-identical rent.</p>
      {:else}
        <p>No city is within ±{tol} pts. Widen the range.</p>
      {/if}
      <p class="vw-note">Purchase multiples aren't years of saving.</p>
    </aside>
  </div>
  {/if}
</article>
