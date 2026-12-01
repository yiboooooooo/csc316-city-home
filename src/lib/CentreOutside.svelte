<!--
  CentreOutside: does moving out of the city centre lower the rent burden, and what burden remains?
  Dumbbell rows: filled dot = centre one-bedroom rent / salary, hollow dot = outside-centre rent / salary,
  both on one zero-based % axis (same city salary for both). Exceptions where outside costs more are
  drawn in the "buy" orange, not hidden. Rows glide when sorting or paging; the axis eases between windows.
  The aside shows the distribution of savings across the active country (points of salary or % of rent),
  with the focus city marked. Hover anything for details; click a row or bar to select a city.
  Keyboard: arrow keys / Page Up / Page Down / Home / End move the shared focus city through the list.
  Props: cities (array), focusId (bindable, shared with the other shortlist views).
-->
<script>
  import { scaleLinear, max, median, bin, format } from 'd3';
  import { tick } from 'svelte';
  import { fade } from 'svelte/transition';
  import { showTip, hideTip } from './tip.svelte.js';
  import { C } from './palette.js';
  import { tweened, short, clamp, navStep, ms } from './ShortlistKit.svelte.js';
  import './views.css';
  let { cities = [], focusId = $bindable() } = $props();
  const uid = $props.id();

  const f1 = format('.1f'), f0 = format(',.0f'), fs = format('.1~f');
  const ROWS = 10, ROW_H = 32, LEFT = 170, RIGHT = 560, W = 700, TOP = 22;
  let order = $state('centre');   // centre | drop | name
  let unit = $state('pts');       // pts (percentage points of salary) | pct (% lower rent)
  let country = $state(null);     // null = follow the focus city's country

  const all = $derived(cities.filter(d => d.rent_burden != null && d.rent_outside_burden != null));
  const focus = $derived(all.find(d => d.id === focusId));
  const countryNow = $derived(country ?? focus?.country ?? 'Canada');
  const countries = $derived([...new Set(all.map(d => d.country))].sort());
  // Saving: positive = outside is cheaper. pts = burden points of salary; pct = % lower rent.
  const save = (d, u = unit) => u === 'pts' ? d.rent_burden - d.rent_outside_burden : d.rent_reduction_pct;
  const fmtSave = (v, u = unit) => `${v > 0 ? '−' : v < 0 ? '+' : ''}${f1(Math.abs(v))}${u === 'pts' ? ' pts' : '%'}`;
  const list = $derived(all.filter(d => countryNow === 'All' || d.country === countryNow).sort((a, b) =>
    (order === 'name' ? a.city.localeCompare(b.city) : order === 'drop' ? save(b) - save(a) : b.rent_burden - a.rent_burden) || a.id.localeCompare(b.id)));
  const idx = $derived(list.findIndex(d => d.id === focusId));

  // ---- scrolling window (same mechanics as the ranking) ----
  let start = $state(0);
  const fit = s => clamp(s, 0, Math.max(0, list.length - ROWS));
  $effect(() => { start = fit((idx >= 0 ? idx : 0) - Math.floor(ROWS / 2)); });
  const nVis = $derived(Math.min(ROWS, list.length));
  const buf = $derived.by(() => {
    const b0 = Math.max(0, start - ROWS);
    return list.slice(b0, start + 2 * ROWS).map((d, i) => ({ d, i: b0 + i }));
  });
  const target = $derived.by(() => {
    const y = {};
    for (const r of buf) y[r.d.id] = (r.i - start) * ROW_H;
    const win = list.slice(start, start + ROWS);
    return { y, dmax: scaleLinear().domain([0, Math.max(60, max(win, d => Math.max(d.rent_burden, d.rent_outside_burden)) || 60)]).nice().domain()[1] };
  });
  const lay = tweened(() => target);
  const x = $derived(scaleLinear().domain([0, lay.current.dmax]).range([LEFT, RIGHT]));
  const xTicks = $derived(scaleLinear().domain([0, target.dmax]).ticks(5));
  const H = $derived(Math.max(1, nVis) * ROW_H + TOP + 34);
  const rowY = id => TOP + ROW_H / 2 + (lay.current.y[id] ?? target.y[id] ?? 0);
  const cx = v => Math.min(x(v), RIGHT + 24);
  const tabId = $derived(idx >= start && idx < start + ROWS ? focusId : list[start]?.id);
  let rowEls = {};

  // ---- savings distribution for the active country ----
  const DOM = { pts: [-10, 50, 2.5], pct: [-20, 80, 5] };
  const HW = 240, HH = 106, HB = 70;
  const dist = $derived.by(() => {
    const [a, z, step] = DOM[unit];
    const th = []; for (let t = a; t < z - 1e-9; t += step) th.push(t);
    return bin().value(d => clamp(save(d), a, z - 1e-6)).domain([a, z]).thresholds(th)(list);
  });
  const hxs = $derived(scaleLinear().domain(DOM[unit].slice(0, 2)).range([4, HW - 4]));
  const dh = tweened(() => { const m = max(dist, b => b.length) || 1; return dist.map(b => (HB - 8) * b.length / m); });
  const fBin = $derived(focus && list.includes(focus) ? dist.findIndex(b => b.includes(focus)) : -1);
  const med = $derived(median(list, d => save(d)));
  let hBin = $state(-1);
  const edgeLbl = (b, i) => `${i === dist.length - 1 ? `${fs(b.x0)}+` : `${fs(b.x0)}–${fs(b.x1)}`}${unit === 'pts' ? ' pts' : '%'}`;
  function distTip(e, b, i) {
    hBin = i;
    showTip(e, b.x1 <= 0 ? 'Outside costs more' : `Saves ${edgeLbl(b, i)}`, [`<b>${b.length}</b> of ${list.length} cities`, ...(b.length ? ['Click to jump'] : [])]);
  }
  function distClick(b) {
    if (!b.length) return;
    const m = (b.x0 + b.x1) / 2;
    focusId = [...b].sort((p, q) => Math.abs(save(p) - m) - Math.abs(save(q) - m) || p.id.localeCompare(q.id))[0].id;
  }

  const lower = $derived(all.filter(d => d.rent_outside_burden < d.rent_burden).length);
  function rowTip(e, d) {
    const v = save(d, 'pts');
    showTip(e, `${d.city}, ${d.country}`, [
      `Centre <b>${f1(d.rent_burden)}%</b> of salary · US$${f0(d.rent_c)}`,
      `Outside <b>${f1(d.rent_outside_burden)}%</b> · US$${f0(d.rent_o)}`,
      v >= 0 ? `Saves <b>${f1(v)} pts</b> · rent ${f1(d.rent_reduction_pct)}% lower` : `Outside costs <b>${f1(-v)} pts</b> more`]);
  }
  function key(e, i) {
    if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); focusId = list[i].id; return; }
    const step = navStep(e.key, ROWS);
    if (step == null) return;
    e.preventDefault(); hideTip();
    const d = list[clamp(i + step, 0, list.length - 1)];
    focusId = d.id;
    tick().then(() => requestAnimationFrame(() => rowEls[d.id]?.focus({ preventScroll: true })));
  }
  const page = s => { start = fit(s); };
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
        {#each [['centre', 'Centre rent'], ['drop', 'Saving'], ['name', 'A–Z']] as [k, l]}
          <button role="radio" aria-checked={order === k} class:on={order === k} onclick={() => order = k}>{l}</button>
        {/each}
      </div>
      <div class="seg" role="radiogroup" aria-label="Saving unit">
        {#each [['pts', 'pts'], ['pct', '%']] as [k, l]}
          <button role="radio" aria-checked={unit === k} class:on={unit === k} onclick={() => unit = k} title={k === 'pts' ? 'Percentage points of salary' : 'Percent lower rent'}>{l}</button>
        {/each}
      </div>
    </div>
  </div>

  <div class="vw-grid">
    <div>
      <div class="vw-legend">
        <span><svg width="12" height="12" aria-hidden="true"><circle cx="6" cy="6" r="5" fill={C.rent}/></svg>Centre</span>
        <span><svg width="12" height="12" aria-hidden="true"><circle cx="6" cy="6" r="4.5" fill="#fff" stroke={C.rent} stroke-width="2"/></svg>Outside centre</span>
        <span><svg width="12" height="12" aria-hidden="true"><circle cx="6" cy="6" r="4.5" fill="#fff" stroke={C.buy} stroke-width="2"/></svg>Outside costs more</span>
      </div>
      {#if list.length}
      <div class="vw-scroll">
        <svg viewBox={`0 0 ${W} ${H}`} class="vw-list" role="group" aria-label={`Centre versus outside-centre rent burden, ${start + 1} to ${start + nVis} of ${list.length} cities`} onpointerleave={hideTip}>
          <defs><clipPath id={`${uid}-clip`}><rect x="0" y={TOP} width={W} height={nVis * ROW_H}/></clipPath></defs>
          <text x={W - 8} y="12" text-anchor="end" class="vw-axis">{unit === 'pts' ? 'Saving, pts' : 'Rent lower'}</text>
          {#each xTicks.filter(t => x(t) <= RIGHT + 0.5) as tk (tk)}
            <g transition:fade={{ duration: ms(200) }}>
              <line x1={x(tk)} x2={x(tk)} y1={TOP} y2={H - 30} class="vw-grid-line"/>
              <text x={x(tk)} y={H - 12} text-anchor="middle" class="vw-tick">{tk}%</text>
            </g>
          {/each}
          {#if lay.current.dmax >= 50}
            <line x1={x(50)} x2={x(50)} y1={TOP} y2={H - 30} stroke={C.ink} stroke-dasharray="3 4" opacity=".35"/>
            <text x={x(50)} y="12" text-anchor="middle" class="vw-tick">half of salary</text>
          {/if}
          <g clip-path={`url(#${uid}-clip)`} role="listbox" aria-label="Cities" tabindex="-1">
            {#each buf as { d, i } (d.id)}
              {@const y = rowY(d.id)}
              {@const up = d.rent_outside_burden > d.rent_burden}
              {@const sel = d.id === focusId}
              {@const v = save(d)}
              <g class="vw-row" class:sel role="option" aria-selected={sel} tabindex={d.id === tabId ? 0 : -1} bind:this={rowEls[d.id]} in:fade={{ duration: ms(240) }}
                aria-label={`${d.city}, ${d.country}: centre ${f1(d.rent_burden)}%, outside ${f1(d.rent_outside_burden)}%`}
                onclick={() => focusId = d.id} onkeydown={e => key(e, i)} onpointermove={e => rowTip(e, d)}>
                <rect class="vw-hl" x="0" y={y - ROW_H / 2 + 1} width={W} height={ROW_H - 2} rx="8"/>
                <text x="12" y={y + 4.5} class="vw-name">{short(d.city, countryNow === 'All' ? 12 : 19)}</text>
                {#if countryNow === 'All'}<text x={LEFT - 14} y={y + 4.5} text-anchor="end" class="vw-sub">{short(d.country, 9)}</text>{/if}
                <line x1={cx(d.rent_outside_burden)} x2={cx(d.rent_burden)} y1={y} y2={y} stroke={up ? C.buySoft : '#d0d5dd'} stroke-width="3" stroke-linecap="round"/>
                <circle cx={cx(d.rent_burden)} cy={y} r="6" fill={C.rent}/>
                <circle cx={cx(d.rent_outside_burden)} cy={y} r="5.5" fill="#fff" stroke={up ? C.buy : C.rent} stroke-width="2.2"/>
                <text x={W - 8} y={y + 4.5} text-anchor="end" class="vw-val" fill={up ? '#d9431a' : C.ink}>{fmtSave(v)}</text>
              </g>
            {/each}
          </g>
        </svg>
      </div>
      <div class="vw-pager">
        <button disabled={start === 0} onclick={() => page(start - ROWS)} aria-label="Previous ten">↑</button>
        <button disabled={start + ROWS >= list.length} onclick={() => page(start + ROWS)} aria-label="Next ten">↓</button>
        {#if focus && idx >= 0 && (idx < start || idx >= start + ROWS)}<button onclick={() => page(idx - Math.floor(ROWS / 2))}>Back to {short(focus.city, 18)}</button>{/if}
        <span>{start + 1}–{start + nVis} of {list.length} · {countryNow === 'All' ? 'all countries' : countryNow}</span>
        <span class="vw-kbd" aria-hidden="true"><kbd>↑</kbd><kbd>↓</kbd> move</span>
      </div>
      {/if}
    </div>

    <aside class="vw-aside" aria-live="polite">
      {#if focus}
        <span class="vw-over">{focus.city}</span>
        <div class="big sm">{f0(focus.rent_burden)}<small>%</small><span class="vw-arrow">→</span>{f0(focus.rent_outside_burden)}<small>%</small></div>
        <p>{#if save(focus, 'pts') > 0}Moving out saves <strong>{unit === 'pts' ? `${f1(save(focus, 'pts'))} pts` : `${f1(focus.rent_reduction_pct)}%`}</strong>{unit === 'pts' ? ' of salary' : ' on rent'}.{:else}Outside isn't cheaper here.{/if}{#if focus.rent_outside_burden > 50}{' '}Still over half of salary.{/if}</p>
      {/if}
      <span class="vw-over">Savings · {countryNow === 'All' ? 'all countries' : short(countryNow, 18)}</span>
      <svg viewBox={`0 0 ${HW} ${HH}`} class="vw-mini" role="img" aria-label={`Distribution of savings across ${list.length} cities; median ${med != null ? fmtSave(med) : 'n/a'}`}
        onpointerleave={() => { hBin = -1; hideTip(); }}>
        {#each dist as b, i}
          {@const h = dh.current[i] ?? 0}
          <!-- svelte-ignore a11y_click_events_have_key_events, a11y_no_static_element_interactions -->
          <g onpointermove={e => distTip(e, b, i)} onclick={() => distClick(b)} style:cursor={b.length ? 'pointer' : 'default'}>
            <rect x={hxs(b.x0)} width={hxs(b.x1) - hxs(b.x0)} y="0" height={HB} fill="transparent"/>
            <rect x={hxs(b.x0) + 0.75} width={Math.max(0, hxs(b.x1) - hxs(b.x0) - 1.5)} y={HB - h} height={h} rx="1.5" class="vw-bar"
              fill={i === fBin ? C.ink : b.x1 <= 0 ? (i === hBin ? C.buy : C.buySoft) : (i === hBin ? C.rent : C.rentSoft)}/>
          </g>
        {/each}
        <line x1="4" x2={HW - 4} y1={HB + 0.5} y2={HB + 0.5} stroke={C.line}/>
        <line x1={hxs(0)} x2={hxs(0)} y1="2" y2={HB + 4} stroke={C.faint} stroke-width="1"/>
        {#if med != null}
          {@const mx = hxs(clamp(med, ...DOM[unit].slice(0, 2)))}
          <line x1={mx} x2={mx} y1="2" y2={HB} stroke={C.ink} stroke-dasharray="2 3" opacity=".55" pointer-events="none"/>
          <text x={mx + (mx > HW - 70 ? -4 : 4)} y="9" text-anchor={mx > HW - 70 ? 'end' : 'start'} class="vw-tick" pointer-events="none">median {fmtSave(med)}</text>
        {/if}
        {#each unit === 'pts' ? [-10, 0, 20, 50] : [-20, 0, 40, 80] as t}
          <text x={hxs(t)} y={HB + 15} text-anchor={t === DOM[unit][0] ? 'start' : t === DOM[unit][1] ? 'end' : 'middle'} class="vw-tick">{t > 0 ? '−' : t < 0 ? '+' : ''}{Math.abs(t)}</text>
        {/each}
        <text x="4" y={HH - 2} class="vw-tick">← costs more</text>
        <text x={HW - 4} y={HH - 2} text-anchor="end" class="vw-tick">saves more →</text>
      </svg>
      <p class="vw-note">Outside is cheaper in {lower} of {all.length} cities. Commuting excluded.</p>
    </aside>
  </div>
</article>
