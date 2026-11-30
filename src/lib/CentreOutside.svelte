<!--
  CentreOutside: does moving out of the city centre lower the rent burden, and what burden remains?
  Dumbbell rows: filled dot = centre one-bedroom rent / salary, hollow dot = outside-centre rent / salary,
  both on one zero-based % axis (same city salary for both). Exceptions where outside costs more are
  drawn in the "buy" orange and labelled, not hidden. Hover a row for details; click to select it.
  Props: cities (array), focusId (bindable, shared with the other shortlist views).
-->
<script>
  import { scaleLinear, max, median, format } from 'd3';
  import { showTip, hideTip } from './tip.svelte.js';
  import { C } from './palette.js';
  import './views.css';
  let { cities = [], focusId = $bindable() } = $props();

  const f1 = format('.1f'), f0 = format(',.0f');
  const ROWS = 10, ROW_H = 32, LEFT = 170, RIGHT = 540, W = 700;
  let order = $state('centre');   // centre | drop | name
  let country = $state(null);     // null = follow the focus city's country

  const all = $derived(cities.filter(d => d.rent_burden != null && d.rent_outside_burden != null));
  const focus = $derived(all.find(d => d.id === focusId));
  const countryNow = $derived(country ?? focus?.country ?? 'Canada');
  const countries = $derived([...new Set(all.map(d => d.country))].sort());
  const list = $derived(all.filter(d => countryNow === 'All' || d.country === countryNow).sort((a, b) =>
    order === 'name' ? a.city.localeCompare(b.city)
    : order === 'drop' ? (b.rent_burden - b.rent_outside_burden) - (a.rent_burden - a.rent_outside_burden)
    : b.rent_burden - a.rent_burden));
  let page = $state(0);
  $effect(() => { // keep the focus city in view when it or the list changes
    const i = list.findIndex(d => d.id === focusId);
    page = i >= 0 ? Math.floor(i / ROWS) : 0;
  });
  const pages = $derived(Math.max(1, Math.ceil(list.length / ROWS)));
  const rows = $derived(list.slice(page * ROWS, page * ROWS + ROWS));
  const x = $derived(scaleLinear().domain([0, Math.max(60, max(rows, d => Math.max(d.rent_burden, d.rent_outside_burden)) || 60)]).nice().range([LEFT, RIGHT]));
  const H = $derived(rows.length * ROW_H + 50);

  const lower = $derived(all.filter(d => d.rent_outside_burden < d.rent_burden).length);
  const medDrop = $derived(median(all, d => 100 * (1 - d.rent_outside_burden / d.rent_burden)));
  const pts = d => d.rent_outside_burden - d.rent_burden;
  function rowTip(e, d) {
    showTip(e, `${d.city}, ${d.country}`, [
      `Centre rent <b>${f1(d.rent_burden)}%</b> of salary (US$${f0(d.rent_c)})`,
      `Outside rent <b>${f1(d.rent_outside_burden)}%</b> (US$${f0(d.rent_o)})`,
      pts(d) <= 0 ? `Saves <b>${f1(-pts(d))} pts</b>, rent ${f1(d.rent_reduction_pct)}% lower` : `Outside costs <b>${f1(pts(d))} pts</b> more`]);
  }
  function key(e, d) { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); focusId = d.id; } }
  const short = (s, n) => s.length > n ? s.slice(0, n - 1) + '…' : s;
</script>

<article class="vw" aria-labelledby="co-title">
  <div class="vw-head">
    <div>
      <span class="vw-kicker">Location</span>
      <h3 id="co-title">Does living outside the centre help?</h3>
      <p>Centre vs outside-centre rent, as a share of the same salary.</p>
    </div>
    <div class="vw-controls">
      <select value={countryNow} onchange={e => { country = e.currentTarget.value; }} aria-label="Country">
        <option value="All">All countries</option>{#each countries as c}<option value={c}>{c}</option>{/each}
      </select>
      <div class="seg" role="radiogroup" aria-label="Sort cities">
        {#each [['centre', 'Centre rent'], ['drop', 'Biggest saving'], ['name', 'A–Z']] as [k, l]}
          <button role="radio" aria-checked={order === k} class:on={order === k} onclick={() => order = k}>{l}</button>
        {/each}
      </div>
    </div>
  </div>

  <div class="vw-grid">
    <div>
      <div class="vw-legend">
        <span><svg width="12" height="12"><circle cx="6" cy="6" r="5" fill={C.rent}/></svg>Centre</span>
        <span><svg width="12" height="12"><circle cx="6" cy="6" r="4.5" fill="#fff" stroke={C.rent} stroke-width="2"/></svg>Outside centre</span>
        <span><svg width="12" height="12"><circle cx="6" cy="6" r="4.5" fill="#fff" stroke={C.buy} stroke-width="2"/></svg>Outside costs more</span>
      </div>
      <svg viewBox={`0 0 ${W} ${H}`} role="img" aria-label={`Centre versus outside-centre rent burden, ${rows.length} cities in ${countryNow}`} onpointerleave={hideTip}>
        {#each x.ticks(5) as tk}
          <line x1={x(tk)} x2={x(tk)} y1="14" y2={H - 30} class="vw-grid-line"/>
          <text x={x(tk)} y={H - 12} text-anchor="middle" class="vw-tick">{tk}%</text>
        {/each}
        {#if x.domain()[1] >= 50}
          <line x1={x(50)} x2={x(50)} y1="14" y2={H - 30} stroke={C.ink} stroke-dasharray="3 4" opacity=".35"/>
          <text x={x(50)} y="8" text-anchor="middle" class="vw-tick">half of salary</text>
        {/if}
        {#each rows as d, i (d.id)}
          {@const y = 30 + i * ROW_H}
          {@const up = pts(d) > 0}
          {@const sel = d.id === focusId}
          <!-- svelte-ignore a11y_no_noninteractive_tabindex -->
          <g class="vw-row" role="button" tabindex="0" aria-label={`${d.city}: centre ${f1(d.rent_burden)}%, outside ${f1(d.rent_outside_burden)}%`}
            onclick={() => focusId = d.id} onkeydown={e => key(e, d)} onpointermove={e => rowTip(e, d)}>
            <rect class="vw-hl" x="0" y={y - ROW_H / 2 + 1} width={W} height={ROW_H - 2} rx="8" fill={sel ? C.hl : 'transparent'}/>
            <text x="12" y={y + 4.5} class="vw-name" font-weight={sel ? 650 : 450}>{short(d.city, 16)}</text>
            {#if countryNow === 'All'}<text x={LEFT - 14} y={y + 4.5} text-anchor="end" class="vw-sub">{short(d.country, 10)}</text>{/if}
            <line x1={x(d.rent_outside_burden)} x2={x(d.rent_burden)} y1={y} y2={y} stroke={up ? C.buySoft : '#d0d5dd'} stroke-width="3" stroke-linecap="round"/>
            <circle cx={x(d.rent_burden)} cy={y} r="6" fill={C.rent}/>
            <circle cx={x(d.rent_outside_burden)} cy={y} r="5.5" fill="#fff" stroke={up ? C.buy : C.rent} stroke-width="2.2"/>
            <text x={W - 8} y={y + 4.5} text-anchor="end" class="vw-val" fill={up ? '#d9431a' : C.ink}>{up ? '+' : '−'}{f1(Math.abs(pts(d)))} pts</text>
          </g>
        {/each}
      </svg>
      <div class="vw-pager">
        <button disabled={page === 0} onclick={() => page--}>↑ Previous</button>
        <button disabled={page >= pages - 1} onclick={() => page++}>Next ↓</button>
        <span>{page * ROWS + 1}–{Math.min(list.length, page * ROWS + ROWS)} of {list.length} · {countryNow === 'All' ? 'all countries' : countryNow}</span>
      </div>
    </div>

    <aside class="vw-aside" aria-live="polite">
      {#if focus}
        <span class="vw-over">{focus.city}</span>
        <div class="big">{f0(focus.rent_burden)}<small>%</small> → {f0(focus.rent_outside_burden)}<small>%</small></div>
        <p>{#if pts(focus) < 0}Moving out saves <strong>{f1(-pts(focus))} pts</strong> of salary.{:else}Outside isn't cheaper here.{/if}{#if focus.rent_outside_burden > 50}{' '}Still over half of salary.{/if}</p>
      {/if}
      <p class="vw-note">Across {all.length} cities, outside is cheaper in {lower}, with a median saving of {f0(medDrop)}%. Commuting costs are not included.</p>
    </aside>
  </div>
</article>
