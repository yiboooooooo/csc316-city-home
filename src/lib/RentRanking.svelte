<!--
  RentRanking: where does a city stand on rent burden among the 922 cities with complete rent and salary?
  Top: histogram of the active subset (hover a bar for its range, count and example cities; click to jump there),
  with the focus city marked. Below: a window of ranked lollipops around the focus city.
  Ranks are always within the active subset, and the denominator is shown.
  Props: cities (array), focusId (bindable, shared with the other shortlist views).
-->
<script>
  import { scaleLinear, max, bin, format } from 'd3';
  import { showTip, hideTip } from './tip.svelte.js';
  import { C } from './palette.js';
  import './views.css';
  let { cities = [], focusId = $bindable() } = $props();

  const f1 = format('.1f'), f0 = format(',.0f');
  const ROWS = 10, ROW_H = 30, LEFT = 220, RIGHT = 620, W = 700, CAP = 150;
  let country = $state('All');
  let dir = $state('desc');
  let hoverBin = $state(-1);

  const all = $derived(cities.filter(d => d.rent_burden != null));
  const countries = $derived([...new Set(all.map(d => d.country))].sort());
  const subset = $derived(all.filter(d => country === 'All' || d.country === country)
    .sort((a, b) => dir === 'desc' ? b.rent_burden - a.rent_burden : a.rent_burden - b.rent_burden));
  const focus = $derived(all.find(d => d.id === focusId));
  const idx = $derived(subset.findIndex(d => d.id === focusId));
  let start = $state(0);
  $effect(() => { start = Math.max(0, Math.min(subset.length - ROWS, (idx >= 0 ? idx : 0) - Math.floor(ROWS / 2))); });
  const rows = $derived(subset.slice(start, start + ROWS));
  const x = $derived(scaleLinear().domain([0, max(rows, d => d.rent_burden) || 50]).nice().range([LEFT, RIGHT]));
  const H = $derived(rows.length * ROW_H + 44);

  // Histogram: values above CAP are pooled into the last bin so the long tail does not flatten the rest.
  const HX = scaleLinear().domain([0, CAP]).range([10, W - 10]);
  const bins = $derived(bin().value(d => Math.min(d.rent_burden, CAP)).domain([0, CAP + 0.001]).thresholds(30)(subset));
  const HY = $derived(scaleLinear().domain([0, max(bins, b => b.length) || 1]).range([0, 72]));
  const focusBin = $derived(focus && idx >= 0 ? bins.findIndex(b => b.includes(focus)) : -1);
  const share = $derived(focus && idx >= 0 ? 100 * subset.filter(d => d.rent_burden < focus.rent_burden).length / subset.length : null);

  function binTip(e, b, i) {
    hoverBin = i;
    const top = [...b].sort((p, q) => q.rent_burden - p.rent_burden).slice(0, 3).map(d => d.city).join(', ');
    showTip(e, `${f0(b.x0)}–${b.x1 > CAP ? `${CAP}%+` : `${f0(b.x1)}%`} of salary`,
      [`<b>${b.length}</b> ${b.length === 1 ? 'city' : 'cities'} (${f1(100 * b.length / subset.length)}%)`, ...(top ? [`e.g. ${top}`] : []), ...(b.length ? ['Click to jump here'] : [])]);
  }
  function binClick(b) {
    if (!b.length) return;
    const mid = (b.x0 + Math.min(b.x1, CAP)) / 2;
    focusId = [...b].sort((p, q) => Math.abs(p.rent_burden - mid) - Math.abs(q.rent_burden - mid))[0].id;
  }
  function rowTip(e, d, rank) {
    showTip(e, `${d.city}, ${d.country}`, [`Rank <b>#${rank}</b> of ${subset.length}`, `Rent <b>${f1(d.rent_burden)}%</b> of monthly salary`, `US$${f0(d.rent_c)} rent · US$${f0(d.salary)} salary`]);
  }
  function key(e, d) { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); focusId = d.id; } }
  const short = (s, n) => s.length > n ? s.slice(0, n - 1) + '…' : s;
</script>

<article class="vw" aria-labelledby="rk-title">
  <div class="vw-head">
    <div>
      <span class="vw-kicker">Renting</span>
      <h3 id="rk-title">Where does it rank on rent?</h3>
      <p>Rent as a share of monthly salary, across {subset.length} cities.</p>
    </div>
    <div class="vw-controls">
      <select bind:value={country} aria-label="Filter by country"><option value="All">All countries</option>{#each countries as c}<option value={c}>{c}</option>{/each}</select>
      <div class="seg" role="radiogroup" aria-label="Sort order">
        <button role="radio" aria-checked={dir === 'desc'} class:on={dir === 'desc'} onclick={() => dir = 'desc'}>Highest first</button>
        <button role="radio" aria-checked={dir === 'asc'} class:on={dir === 'asc'} onclick={() => dir = 'asc'}>Lowest first</button>
      </div>
    </div>
  </div>

  <div class="vw-grid">
    <div>
      <svg viewBox={`0 0 ${W} 104`} role="img" aria-label={`Distribution of rent burden across ${subset.length} cities`} onpointerleave={() => { hoverBin = -1; hideTip(); }}>
        {#each bins as b, i}
          <!-- svelte-ignore a11y_click_events_have_key_events, a11y_no_static_element_interactions -->
          <g onpointermove={e => binTip(e, b, i)} onclick={() => binClick(b)} style="cursor:pointer">
            <rect x={HX(b.x0)} width={HX(b.x1) - HX(b.x0)} y="0" height="80" fill="transparent"/>
            <rect x={HX(b.x0) + 1} width={Math.max(0, HX(b.x1) - HX(b.x0) - 2)} y={80 - HY(b.length)} height={HY(b.length)} rx="2"
              fill={i === focusBin ? C.ink : i === hoverBin ? C.rent : C.rentSoft}/>
          </g>
        {/each}
        <line x1="10" x2={W - 10} y1="80.5" y2="80.5" stroke={C.line}/>
        {#each [0, 25, 50, 75, 100, 125] as tk}<text x={HX(tk)} y="98" text-anchor="middle" class="vw-tick">{tk}%</text>{/each}
        <text x={W - 10} y="98" text-anchor="end" class="vw-tick">{CAP}%+</text>
        {#if focusBin >= 0}
          {@const fx = HX(Math.min(focus.rent_burden, CAP))}
          <text x={fx} y={80 - HY(bins[focusBin].length) - 8} text-anchor={fx > W - 80 ? 'end' : fx < 80 ? 'start' : 'middle'} class="vw-val" pointer-events="none">{focus.city}</text>
        {/if}
      </svg>

      <svg viewBox={`0 0 ${W} ${H}`} role="img" aria-label={`Cities ranked ${start + 1} to ${start + rows.length} by rent burden`} style="margin-top:14px" onpointerleave={hideTip}>
        {#each x.ticks(5) as tk}
          <line x1={x(tk)} x2={x(tk)} y1="4" y2={H - 30} class="vw-grid-line"/>
          <text x={x(tk)} y={H - 12} text-anchor="middle" class="vw-tick">{tk}%</text>
        {/each}
        {#each rows as d, i (d.id)}
          {@const y = 20 + i * ROW_H}
          {@const sel = d.id === focusId}
          <!-- svelte-ignore a11y_no_noninteractive_tabindex -->
          <g class="vw-row" role="button" tabindex="0" aria-label={`Rank ${start + i + 1}: ${d.city}, ${f1(d.rent_burden)}%`}
            onclick={() => focusId = d.id} onkeydown={e => key(e, d)} onpointermove={e => rowTip(e, d, start + i + 1)}>
            <rect class="vw-hl" x="0" y={y - ROW_H / 2 + 1} width={W} height={ROW_H - 2} rx="8" fill={sel ? C.hl : 'transparent'}/>
            <text x="36" y={y + 4.5} text-anchor="end" class="vw-sub">{start + i + 1}</text>
            <text x="48" y={y + 4.5} class="vw-name" font-weight={sel ? 650 : 450}>{short(d.city, 15)}</text>
            <text x={LEFT - 12} y={y + 4.5} text-anchor="end" class="vw-sub">{short(d.country, 13)}</text>
            <line x1={x(0)} x2={x(d.rent_burden)} y1={y} y2={y} stroke={sel ? C.ink : C.rentSoft} stroke-width="2.5" stroke-linecap="round"/>
            <circle cx={x(d.rent_burden)} cy={y} r={sel ? 6.5 : 5} fill={sel ? C.ink : C.rent}/>
            <text x={x(d.rent_burden) + 12} y={y + 4.5} class="vw-val">{f1(d.rent_burden)}%</text>
          </g>
        {/each}
      </svg>
      <div class="vw-pager">
        <button disabled={start === 0} onclick={() => start = Math.max(0, start - ROWS)}>↑ Higher</button>
        <button disabled={start + ROWS >= subset.length} onclick={() => start = Math.min(subset.length - ROWS, start + ROWS)}>Lower ↓</button>
        {#if idx >= 0 && (idx < start || idx >= start + ROWS)}<button onclick={() => start = Math.max(0, Math.min(subset.length - ROWS, idx - Math.floor(ROWS / 2)))}>Back to {focus.city}</button>{/if}
        <span>{start + 1}–{start + rows.length} of {subset.length}</span>
      </div>
    </div>

    <aside class="vw-aside" aria-live="polite">
      {#if focus && idx >= 0}
        <span class="vw-over">{focus.city}</span>
        <div class="big">#{idx + 1}<small> / {subset.length}</small></div>
        <p>Rent takes <strong>{f1(focus.rent_burden)}%</strong> of salary, more than in <strong>{f0(share)}%</strong> of {country === 'All' ? 'cities' : `${country}'s cities`}.</p>
      {:else if focus}
        <p>{focus.city} isn't in {country}. Switch to all countries to see its rank.</p>
      {/if}
      <p class="vw-note">Ranking rent alone is half the picture. Keep scrolling.</p>
    </aside>
  </div>
</article>
