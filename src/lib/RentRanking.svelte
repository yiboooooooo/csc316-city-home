<!--
  RentRanking: where does a city stand on rent burden among the 922 cities with complete rent and salary?
  Top: histogram of the active country (hover a bar for its range and examples; click to jump there;
  drag to brush a rent range that filters the ranking). Below: a smoothly scrolling window of ranked
  lollipops around the focus city. Ranks are always within the active subset, and the denominator is shown.
  Keyboard: arrow keys / Page Up / Page Down / Home / End move the shared focus city through the ranking.
  Props: cities (array), focusId (bindable, shared with the other shortlist views).
-->
<script>
  import { scaleLinear, max, bin, format } from 'd3';
  import { tick } from 'svelte';
  import { fade } from 'svelte/transition';
  import { showTip, hideTip } from './tip.svelte.js';
  import { C } from './palette.js';
  import { tweened, toSvg, short, clamp, navStep, ms } from './ShortlistKit.svelte.js';
  import './views.css';
  let { cities = [], focusId = $bindable() } = $props();
  const uid = $props.id();

  const f1 = format('.1f'), f0 = format(',.0f');
  const ROWS = 10, ROW_H = 30, LEFT = 250, RIGHT = 600, W = 700, CAP = 150, TOP = 6;
  const HT = 24, HB = 96;                          // histogram bar top / baseline
  let country = $state('All');
  let dir = $state('desc');
  let range = $state(null);                        // [lo, hi] brushed rent range; hi >= CAP means open-ended
  let hoverBin = $state(-1);

  const all = $derived(cities.filter(d => d.rent_burden != null));
  const countries = $derived([...new Set(all.map(d => d.country))].sort());
  const pool = $derived(all.filter(d => country === 'All' || d.country === country));
  const inRange = (d, r) => !r || (d.rent_burden >= r[0] && (r[1] >= CAP || d.rent_burden < r[1]));
  const subset = $derived(pool.filter(d => inRange(d, range))
    .sort((a, b) => (dir === 'desc' ? b.rent_burden - a.rent_burden : a.rent_burden - b.rent_burden) || a.id.localeCompare(b.id)));
  const focus = $derived(all.find(d => d.id === focusId));
  const idx = $derived(subset.findIndex(d => d.id === focusId));

  // ---- scrolling window: rows live on a continuous strip; the strip glides when `start` changes ----
  let start = $state(0);
  const fit = s => clamp(s, 0, Math.max(0, subset.length - ROWS));
  $effect(() => { start = fit((idx >= 0 ? idx : 0) - Math.floor(ROWS / 2)); });
  const nVis = $derived(Math.min(ROWS, subset.length));
  const buf = $derived.by(() => {           // window plus one page either side, so page moves slide in
    const b0 = Math.max(0, start - ROWS);
    return subset.slice(b0, start + 2 * ROWS).map((d, i) => ({ d, rank: b0 + i + 1 }));
  });
  const target = $derived.by(() => {
    const y = {};
    for (const r of buf) y[r.d.id] = (r.rank - 1 - start) * ROW_H;
    const win = subset.slice(start, start + ROWS);
    return { y, dmax: scaleLinear().domain([0, max(win, d => d.rent_burden) || 50]).nice().domain()[1] };
  });
  const lay = tweened(() => target);
  const x = $derived(scaleLinear().domain([0, lay.current.dmax]).range([LEFT, RIGHT]));
  const xTicks = $derived(scaleLinear().domain([0, target.dmax]).ticks(5));
  const H = $derived(Math.max(1, nVis) * ROW_H + TOP + 34);
  const rowY = id => TOP + ROW_H / 2 + (lay.current.y[id] ?? target.y[id] ?? 0);
  let rowEls = {};

  // ---- histogram (values above CAP pooled in the last bin) + brush ----
  const HX = scaleLinear().domain([0, CAP]).range([10, W - 10]).clamp(true);
  const bins = $derived(bin().value(d => Math.min(d.rent_burden, CAP)).domain([0, CAP + 0.001]).thresholds(30)(pool));
  const hh = tweened(() => { const m = max(bins, b => b.length) || 1; return bins.map(b => (HB - HT) * b.length / m); });
  const focusBin = $derived(focus && pool.includes(focus) ? bins.findIndex(b => b.includes(focus)) : -1);
  const share = $derived(focus && idx >= 0 ? 100 * subset.filter(d => d.rent_burden < focus.rent_burden).length / subset.length : null);
  const binAt = v => bins.findIndex(b => v >= b.x0 && v < b.x1);
  const outside = b => range && (b.x1 <= range[0] || (range[1] < CAP && b.x0 >= range[1]));
  const rangeLabel = $derived(range ? (range[1] >= CAP ? `${range[0]}%+` : `${range[0]}–${range[1]}%`) : '');

  let hsvg = $state(), drag = null, grab = $state(false), edge = $state(false);
  function hpos(e) { return clamp(HX.invert(toSvg(hsvg, e)[0]), 0, CAP); }
  function nearEdge(v) {
    if (!range) return null;
    const px = HX(v);
    return Math.abs(px - HX(range[0])) < 9 ? 0 : Math.abs(px - HX(range[1])) < 9 ? 1 : null;
  }
  function down(e) {
    if (e.button !== 0) return;
    const v = hpos(e);
    drag = { v0: v, edge: nearEdge(v), moved: false };
    grab = true;
    e.currentTarget.setPointerCapture(e.pointerId);
  }
  function move(e) {
    const v = hpos(e);
    edge = nearEdge(v) != null;
    if (!drag) { binTip(e, binAt(v)); return; }
    if (!drag.moved && Math.abs(HX(v) - HX(drag.v0)) < 4) return;
    if (!drag.moved) { drag.moved = true; hideTip(); hoverBin = -1; }
    const r = Math.round(v);
    if (drag.edge === 0) range = [Math.min(r, range[1] - 1), range[1]];
    else if (drag.edge === 1) range = [range[0], Math.max(r, range[0] + 1)];
    else { const a = Math.round(drag.v0); range = [Math.min(a, r), Math.max(a, r, Math.min(a, r) + 1)]; }
  }
  function up(e) {
    if (drag && !drag.moved) binClick(bins[binAt(hpos(e))]);
    drag = null; grab = false;
  }
  function binTip(e, i) {
    hoverBin = i;
    const b = bins[i];
    if (!b) { hideTip(); return; }
    const top = [...b].sort((p, q) => q.rent_burden - p.rent_burden).slice(0, 3).map(d => d.city).join(', ');
    showTip(e, `${f0(b.x0)}–${b.x1 > CAP ? `${CAP}%+` : `${f0(b.x1)}%`} of salary`,
      [`<b>${b.length}</b> ${b.length === 1 ? 'city' : 'cities'} · ${f1(100 * b.length / (pool.length || 1))}%`, ...(top ? [`e.g. ${top}`] : []), 'Click to jump · drag to filter']);
  }
  function binClick(b) {
    if (!b?.length) return;
    const mid = (b.x0 + Math.min(b.x1, CAP)) / 2;
    const d = [...b].sort((p, q) => Math.abs(p.rent_burden - mid) - Math.abs(q.rent_burden - mid))[0];
    if (!inRange(d, range)) range = null;
    focusId = d.id;
  }

  function rowTip(e, d, rank) {
    showTip(e, `${d.city}, ${d.country}`, [`Rank <b>#${rank}</b> of ${subset.length}`, `Rent <b>${f1(d.rent_burden)}%</b> of monthly salary`, `US$${f0(d.rent_c)} rent · US$${f0(d.salary)} salary`]);
  }
  function key(e, i) {
    if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); focusId = subset[i].id; return; }
    const step = navStep(e.key, ROWS);
    if (step == null) return;
    e.preventDefault(); hideTip();
    const d = subset[clamp(i + step, 0, subset.length - 1)];
    focusId = d.id;
    tick().then(() => requestAnimationFrame(() => rowEls[d.id]?.focus({ preventScroll: true })));
  }
  const page = s => { start = fit(s); };
  // Roving tab stop: the focus row if visible, otherwise the first visible row.
  const tabId = $derived(idx >= start && idx < start + ROWS ? focusId : subset[start]?.id);
</script>

<article class="vw" aria-labelledby="rk-title">
  <div class="vw-head">
    <div>
      <span class="vw-kicker">Renting</span>
      <h3 id="rk-title">Where does it rank on rent?</h3>
      <p>Rent as a share of monthly salary.</p>
    </div>
    <div class="vw-controls">
      <select bind:value={country} aria-label="Filter by country"><option value="All">All countries</option>{#each countries as c}<option value={c}>{c}</option>{/each}</select>
      <div class="seg" role="radiogroup" aria-label="Sort order">
        <button role="radio" aria-checked={dir === 'desc'} class:on={dir === 'desc'} onclick={() => dir = 'desc'}>Highest</button>
        <button role="radio" aria-checked={dir === 'asc'} class:on={dir === 'asc'} onclick={() => dir = 'asc'}>Lowest</button>
      </div>
    </div>
  </div>

  <div class="vw-grid">
    <div>
      <div class="vw-cap">
        <span><b>{f0(pool.length)}</b> cities{country === 'All' ? '' : ` in ${country}`}</span>
        {#if range}
          <button class="vw-chip" onclick={() => range = null} aria-label={`Clear rent filter ${rangeLabel}`}>Rent {rangeLabel}<span aria-hidden="true">×</span></button>
        {:else}<span class="vw-hint">Drag to filter · click to jump</span>{/if}
      </div>
      <div class="vw-scroll">
        <svg bind:this={hsvg} viewBox={`0 0 ${W} 116`} role="img" aria-label={`Distribution of rent burden across ${pool.length} cities${range ? `, filtered to ${rangeLabel}` : ''}`}>
          {#each bins as b, i}
            <rect x={HX(b.x0) + 1} width={Math.max(0, HX(b.x1) - HX(b.x0) - 2)} y={HB - (hh.current[i] ?? 0)} height={hh.current[i] ?? 0} rx="2"
              class="vw-bar" fill={i === focusBin ? C.ink : i === hoverBin ? C.rent : C.rentSoft} opacity={outside(b) ? 0.3 : 1}/>
          {/each}
          <line x1="10" x2={W - 10} y1={HB + 0.5} y2={HB + 0.5} stroke={C.line}/>
          {#each [0, 25, 50, 75, 100, 125] as tk}<text x={HX(tk)} y={HB + 16} text-anchor={tk ? 'middle' : 'start'} class="vw-tick">{tk}%</text>{/each}
          <text x={W - 10} y={HB + 16} text-anchor="end" class="vw-tick">{CAP}%+</text>
          {#if range}
            {@const a = HX(range[0])}
            {@const z = HX(Math.min(range[1], CAP))}
            <rect x={a} width={Math.max(1, z - a)} y={HT - 10} height={HB - HT + 10} fill={C.rent} opacity=".07" pointer-events="none"/>
            {#each [a, z] as ex}
              <line x1={ex} x2={ex} y1={HT - 10} y2={HB} stroke={C.rent} stroke-width="1.5" pointer-events="none"/>
              <rect x={ex - 3.5} y={(HT + HB) / 2 - 12} width="7" height="20" rx="3.5" fill="#fff" stroke={C.rent} stroke-width="1.5" pointer-events="none"/>
            {/each}
          {/if}
          {#if focusBin >= 0}
            {@const fx = HX(Math.min(focus.rent_burden, CAP))}
            <text x={fx} y={HB - (hh.current[focusBin] ?? 0) - 7} text-anchor={fx > W - 90 ? 'end' : fx < 90 ? 'start' : 'middle'} class="vw-val" pointer-events="none">{focus.city}</text>
          {/if}
          <!-- svelte-ignore a11y_no_static_element_interactions -->
          <rect x="10" y="0" width={W - 20} height={HB + 2} fill="transparent" class="vw-brush" class:grab class:edge
            onpointerdown={down} onpointermove={move} onpointerup={up} onpointercancel={() => { drag = null; grab = false; }}
            onpointerleave={() => { if (!drag) { hoverBin = -1; hideTip(); } }}/>
        </svg>
      </div>

      {#if subset.length}
        <div class="vw-scroll">
          <svg viewBox={`0 0 ${W} ${H}`} class="vw-list" role="group" aria-label={`Ranking, ${start + 1} to ${start + nVis} of ${subset.length}`} onpointerleave={hideTip}>
            <defs><clipPath id={`${uid}-clip`}><rect x="0" y={TOP} width={W} height={nVis * ROW_H}/></clipPath></defs>
            {#each xTicks.filter(t => x(t) <= RIGHT + 0.5) as tk (tk)}
              <g transition:fade={{ duration: ms(200) }}>
                <line x1={x(tk)} x2={x(tk)} y1={TOP} y2={H - 30} class="vw-grid-line"/>
                <text x={x(tk)} y={H - 12} text-anchor="middle" class="vw-tick">{tk}%</text>
              </g>
            {/each}
            <g clip-path={`url(#${uid}-clip)`} role="listbox" aria-label="Cities ranked by rent burden" tabindex="-1">
              {#each buf as { d, rank } (d.id)}
                {@const y = rowY(d.id)}
                {@const sel = d.id === focusId}
                {@const vx = Math.min(x(d.rent_burden), RIGHT + 30)}
                <g class="vw-row" class:sel role="option" aria-selected={sel} tabindex={d.id === tabId ? 0 : -1} bind:this={rowEls[d.id]}
                  aria-label={`Rank ${rank}: ${d.city}, ${d.country}, ${f1(d.rent_burden)}%`} in:fade={{ duration: ms(240) }}
                  onclick={() => focusId = d.id} onkeydown={e => key(e, rank - 1)} onpointermove={e => rowTip(e, d, rank)}>
                  <rect class="vw-hl" x="0" y={y - ROW_H / 2 + 1} width={W} height={ROW_H - 2} rx="8"/>
                  <text x="36" y={y + 4.5} text-anchor="end" class="vw-sub">{rank}</text>
                  <text x="48" y={y + 4.5} class="vw-name">{short(d.city, 16)}</text>
                  <text x={LEFT - 12} y={y + 4.5} text-anchor="end" class="vw-sub">{short(d.country, 12)}</text>
                  <line x1={x(0)} x2={vx} y1={y} y2={y} class="vw-stem" stroke-width="2.5" stroke-linecap="round"/>
                  <circle cx={vx} cy={y} r={sel ? 6.5 : 5} class="vw-dot"/>
                  <text x={vx + 12} y={y + 4.5} class="vw-val">{f1(d.rent_burden)}%</text>
                </g>
              {/each}
            </g>
          </svg>
        </div>
        <div class="vw-pager">
          <button disabled={start === 0} onclick={() => page(start - ROWS)} aria-label="Previous ten">↑</button>
          <button disabled={start + ROWS >= subset.length} onclick={() => page(start + ROWS)} aria-label="Next ten">↓</button>
          {#if focus && idx >= 0 && (idx < start || idx >= start + ROWS)}<button onclick={() => page(idx - Math.floor(ROWS / 2))}>Back to {short(focus.city, 18)}</button>{/if}
          <span>{start + 1}–{start + nVis} of {subset.length}</span>
          <span class="vw-kbd" aria-hidden="true"><kbd>↑</kbd><kbd>↓</kbd> move</span>
        </div>
      {:else}
        <p class="vw-empty">No cities in {rangeLabel}. <button class="link" onclick={() => range = null}>Clear filter</button></p>
      {/if}
    </div>

    <aside class="vw-aside" aria-live="polite">
      {#if focus && idx >= 0}
        <span class="vw-over">{focus.city}</span>
        <div class="big">#{idx + 1}<small> / {subset.length}</small></div>
        <p>Rent takes <strong>{f1(focus.rent_burden)}%</strong> of salary, more than in <strong>{f0(share)}%</strong> of {country === 'All' ? 'cities' : `${country}'s cities`}{range ? ` in ${rangeLabel}` : ''}.</p>
      {:else if focus}
        <span class="vw-over">{focus.city}</span>
        <p>Outside the current filter.</p>
        <button class="link" onclick={() => { country = 'All'; range = null; }}>Show all cities</button>
      {/if}
      <p class="vw-note">Rent alone is half the picture.</p>
    </aside>
  </div>
</article>
