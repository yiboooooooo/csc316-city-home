<!--
  WorldMap — the project's innovative, linked view.

  Layers (bottom to top): ocean + graticule, countries shaded by the median of their
  sampled cities, a kernel-density "heat" of where the sampled cities are, and one
  dot per city coloured on the same binned scale as the countries.

  Props
    cities           full city array from public/data/cities.json (needs lat/lon/iso_n3)
    selectedCountry  bindable; shared with Figure 2 (dataset country name)
    comparedIds      [first, second] city ids shown in Figure 1; ringed on the map
    onCompare(id,i)  ask the page to put city `id` into Figure 1 slot i (0 or 1)
-->
<script>
  import { onMount } from 'svelte';
  import { geoEqualEarth, geoPath, select, zoom as d3zoom, zoomIdentity,
    contourDensity, scaleThreshold, scaleLinear, quantile, median, max, format, interpolateRgbBasis, quantize, group } from 'd3';
  import { feature, mesh } from 'topojson-client';
  import world from 'world-atlas/countries-50m.json';
  import { showTip, hideTip } from './tip.svelte.js';
  import { C, RAMPS } from './palette.js';

  let { cities = [], selectedCountry = $bindable(null), comparedIds = [], onCompare = () => {}, onPickCity = () => {} } = $props();

  // ---------- static geography ----------
  const W = 960, H = 500;
  const KOSOVO = '000'; // world-atlas has no numeric id for Kosovo; GeoNames gives XK → "000"
  const shapes = feature(world, world.objects.countries).features
    .filter(f => f.id !== '010') // Antarctica: no sampled cities, takes a lot of space
    .map(f => ({ ...f, key: f.id ?? (f.properties.name === 'Kosovo' ? KOSOVO : null) }));
  const borders = mesh(world, world.objects.countries, (a, b) => a !== b);
  const projection = geoEqualEarth().fitExtent([[6, 6], [W - 6, H - 6]], { type: 'FeatureCollection', features: shapes });
  const path = geoPath(projection);
  const planar = geoPath(); // for density contours, already in screen space
  const reduceMotion = typeof window !== 'undefined' && window.matchMedia?.('(prefers-reduced-motion: reduce)').matches;

  const f1 = format('.1f'), f0 = format(',.0f');
  const METRICS = {
    purchase_multiple: { label: 'Buying', long: 'Price of 90 m² ÷ annual salary', fmt: v => `${f1(v)}×`, unit: '×', ramp: RAMPS.purchase_multiple, dot: C.buy },
    rent_burden: { label: 'Renting', long: 'Rent ÷ monthly salary', fmt: v => `${f1(v)}%`, unit: '%', ramp: RAMPS.rent_burden, dot: C.rent }
  };

  // ---------- UI state ----------
  let metric = $state('purchase_multiple');
  let showCountries = $state(true), showDensity = $state(true), showPoints = $state(true);
  let selectedCity = $state(null);
  let hoverKey = $state(null);       // country key under the pointer
  let hoverCity = $state(null);
  let query = $state('');
  let t = $state(zoomIdentity);
  let svgEl, wrapEl;

  const M = $derived(METRICS[metric]);
  const near = $derived(t.k >= 1.8); // semantic-zoom switch

  // ---------- derived data ----------
  const points = $derived(cities.filter(d => d.lat != null).map(d => {
    const [x, y] = projection([d.lon, d.lat]);
    return { ...d, x, y };
  }));
  const byId = $derived(new Map(points.map(d => [d.id, d])));

  // Country summaries: medians of the sampled cities (not national statistics).
  const stats = $derived(new Map([...group(points, d => d.iso_n3)].map(([key, list]) => {
    const vals = list.map(d => d[metric]).filter(v => v != null);
    return [key, {
      key, country: list[0].country, cities: list, n: vals.length,
      med: vals.length ? median(vals) : null,
      rent: median(list, d => d.rent_burden), buy: median(list, d => d.purchase_multiple)
    }];
  })));
  const keyByCountry = $derived(new Map([...stats.values()].map(s => [s.country, s.key])));

  // Six classes cut at city-level sextiles, rounded so the legend reads cleanly.
  const thresholds = $derived.by(() => {
    const v = points.map(d => d[metric]).filter(x => x != null).sort((a, b) => a - b);
    const cuts = [1, 2, 3, 4, 5].map(i => Math.round(quantile(v, i / 6)));
    return [...new Set(cuts)];
  });
  const colour = $derived(scaleThreshold().domain(thresholds).range(quantize(interpolateRgbBasis(M.ramp), thresholds.length + 1)));

  // Kernel density of sampled-city locations (independent of the metric).
  const density = $derived(contourDensity().x(d => d.x).y(d => d.y).size([W, H]).bandwidth(11).thresholds(9)(points));

  const focus = $derived(selectedCountry ? stats.get(keyByCountry.get(selectedCountry)) : null);
  const focusShape = $derived(selectedCountry ? shapes.find(s => s.key === keyByCountry.get(selectedCountry) || s.properties.name === selectedCountry) : null);
  const city = $derived(selectedCity ? byId.get(selectedCity) : null);
  const ranked = $derived(focus ? focus.cities.filter(d => d[metric] != null).sort((a, b) => b[metric] - a[metric]) : []);
  const globalRanked = $derived(points.filter(d => d[metric] != null).sort((a, b) => b[metric] - a[metric]));
  const comparableCountries = $derived([...stats.values()].filter(s => s.n >= 3 && s.med != null).sort((a, b) => b.med - a.med));
  const focusRank = $derived(focus ? comparableCountries.findIndex(s => s.key === focus.key) + 1 : 0);
  const stripScale = $derived(scaleLinear().domain([0, max(ranked, d => d[metric]) || 1]).nice().range([10, 270]));
  const options = $derived(points.map(d => `${d.city}, ${d.country}`).sort());

  // ---------- zoom ----------
  // Plain wheel scrolls the page; ⌘/Ctrl + wheel (and trackpad pinch, which sets ctrlKey) zooms.
  const zoomer = d3zoom().scaleExtent([1, 14]).translateExtent([[0, 0], [W, H]])
    .filter(e => (e.type === 'wheel' ? e.ctrlKey || e.metaKey : !e.button))
    .on('zoom', e => { t = e.transform; hideTip(); });
  onMount(() => { select(svgEl).call(zoomer).on('dblclick.zoom', null); });

  function go(transform) {
    select(svgEl).transition().duration(reduceMotion ? 0 : 850).call(zoomer.transform, transform);
  }
  function fitBox([[x0, y0], [x1, y1]], cap = 8) {
    const w = Math.max(x1 - x0, 40), h = Math.max(y1 - y0, 30);
    const k = Math.max(1, Math.min(cap, 0.8 / Math.max(w / W, h / H)));
    go(zoomIdentity.translate(W / 2, H / 2).scale(k).translate(-(x0 + x1) / 2, -(y0 + y1) / 2));
  }
  function zoomToCountry(name) {
    const s = stats.get(keyByCountry.get(name));
    // Frame the sampled cities when there are several (avoids Alaska, overseas territories...).
    if (s && s.cities.length > 1) {
      const xs = s.cities.map(d => d.x), ys = s.cities.map(d => d.y);
      fitBox([[Math.min(...xs) - 18, Math.min(...ys) - 18], [Math.max(...xs) + 18, Math.max(...ys) + 18]]);
    } else {
      const shape = shapes.find(f => f.key === keyByCountry.get(name) || f.properties.name === name);
      if (shape) fitBox(path.bounds(shape)); else if (s) fitBox([[s.cities[0].x - 30, s.cities[0].y - 20], [s.cities[0].x + 30, s.cities[0].y + 20]]);
    }
  }
  const zoomBy = f => select(svgEl).transition().duration(reduceMotion ? 0 : 300).call(zoomer.scaleBy, f);
  function resetView() { selectedCountry = null; selectedCity = null; query = ''; go(zoomIdentity); }

  // Follow selections made elsewhere on the page (Figure 2 dropdown / rows).
  let lastZoomed = selectedCountry; // keep the world view on first load
  $effect(() => {
    const name = selectedCountry;
    if (name === lastZoomed || !svgEl) return;
    lastZoomed = name;
    if (selectedCity && byId.get(selectedCity)?.country !== name) selectedCity = null;
    if (name) zoomToCountry(name); else go(zoomIdentity);
  });

  // ---------- interaction helpers ----------
  function hoverShape(e, s) {
    hoverKey = s.key;
    const st = stats.get(s.key);
    const name = st?.country ?? s.properties.name;
    showTip(e, name, st
      ? [`${st.cities.length} ${st.cities.length === 1 ? 'city' : 'cities'} sampled`,
         st.med != null ? `Median ${M.label.toLowerCase()} <b>${M.fmt(st.med)}</b>` : 'No complete values',
         st.cities.length < 3 ? 'Few cities: read with care' : 'Click to zoom in']
      : ['No cities in the 2022 data']);
  }
  function hoverPoint(e, d) {
    e.stopPropagation();
    hoverCity = d.id; hoverKey = null;
    showTip(e, `${d.city}, ${d.country}`, [
      `Rent <b>${d.rent_burden != null ? f1(d.rent_burden) + '%' : 'n/a'}</b> of monthly salary`,
      `Buying <b>${d.purchase_multiple != null ? f1(d.purchase_multiple) + '×' : 'n/a'}</b> annual salary`,
      `Salary US$${f0(d.salary)}/month`]);
  }
  function clearHover() { hideTip(); hoverKey = null; hoverCity = null; }
  function clickShape(s) {
    const st = stats.get(s.key);
    const name = st?.country ?? s.properties.name;
    selectedCity = null;
    if (selectedCountry === name) { selectedCountry = null; return; }
    selectedCountry = name;
  }
  function pickCity(id, zoomIn = true) {
    const d = byId.get(id); if (!d) return;
    selectedCity = id; onPickCity(id);
    lastZoomed = d.country; selectedCountry = d.country;
    if (zoomIn) { const k = Math.max(t.k, 5); go(zoomIdentity.translate(W / 2, H / 2).scale(k).translate(-d.x, -d.y)); }
  }
  function search() {
    const d = points.find(p => `${p.city}, ${p.country}`.toLowerCase() === query.trim().toLowerCase());
    if (d) pickCity(d.id);
  }
  const ordinal = n => n + (n % 100 >= 11 && n % 100 <= 13 ? 'th' : ['th', 'st', 'nd', 'rd'][n % 10] || 'th');
  const labelled = $derived(new Set([selectedCity, hoverCity, ...comparedIds].filter(Boolean)));
  // When zoomed in, label the largest values in view, skipping any label that would collide
  // (greedy placement in screen space; widths estimated from character count).
  const minorLabels = $derived.by(() => {
    if (t.k < 2.5 || !focus) return [];
    const fs = 13.5, boxes = [];
    for (const id of labelled) { const d = byId.get(id); if (d) { const [x, y] = t.apply([d.x, d.y]); boxes.push([x, y - 24, x + 14 + d.city.length * 9.5, y + 2]); } }
    const out = [];
    const inView = points.filter(d => d[metric] != null && !labelled.has(d.id) && (!focus || d.iso_n3 === focus.key))
      .map(d => [d, t.apply([d.x, d.y])]).filter(([, [x, y]]) => x > 0 && x < W && y > 0 && y < H)
      .sort((a, b) => b[0][metric] - a[0][metric]);
    for (const [d, [x, y]] of inView) {
      const b = [x - 4, y - fs * .55, x + 6 + d.city.length * fs * .55, y + fs * .55];
      if (boxes.some(o => b[0] < o[2] && b[2] > o[0] && b[1] < o[3] && b[3] > o[1])) continue;
      boxes.push(b); out.push(d);
      if (out.length >= 10) break;
    }
    return out;
  });
</script>

<div class="wm">
  <div class="wm-bar">
    <div class="seg" role="radiogroup" aria-label="Measure">
      {#each Object.entries(METRICS) as [k, m]}
        <button role="radio" aria-checked={metric === k} class:on={metric === k} onclick={() => metric = k}><i style:background={m.dot}></i>{m.label}</button>
      {/each}
    </div>
    <div class="seg" aria-label="Layers">
      <button class:on={showCountries} aria-pressed={showCountries} onclick={() => showCountries = !showCountries}>Countries</button>
      <button class:on={showDensity} aria-pressed={showDensity} onclick={() => showDensity = !showDensity}>Density</button>
      <button class:on={showPoints} aria-pressed={showPoints} onclick={() => showPoints = !showPoints}>Cities</button>
    </div>
    <form class="wm-search" onsubmit={e => { e.preventDefault(); search(); }}>
      <label for="wm-search" class="visually-hidden">Find a city</label>
      <input id="wm-search" class="input" list="wm-cities" placeholder="Find a city…" bind:value={query} onchange={search} autocomplete="off">
      <datalist id="wm-cities">{#each options as o}<option value={o}></option>{/each}</datalist>
    </form>
  </div>

  <div class="wm-grid">
    <div class="card wm-map" bind:this={wrapEl}>
      <svg bind:this={svgEl} viewBox={`0 0 ${W} ${H}`} role="img"
        aria-label={`World map of ${points.length} cities. Countries shaded by median ${M.label.toLowerCase()} ratio.`}
        onpointerleave={clearHover}>
        <defs>
          <clipPath id="wm-clip"><rect width={W} height={H} rx="2"/></clipPath>
          <filter id="wm-blur" x="-10%" y="-10%" width="120%" height="120%"><feGaussianBlur stdDeviation="6"/></filter>
        </defs>
        <g clip-path="url(#wm-clip)">
          <rect width={W} height={H} fill="#f3f5f8" onclick={() => { selectedCountry = null; selectedCity = null; }} role="presentation"/>
          <g transform={t.toString()}>
            <!-- Semantic zoom: at world scale colour lives in the countries; zoomed in, it moves to the city dots. -->
            {#each shapes as s (s.properties.name + s.id)}
              {@const st = stats.get(s.key)}
              <path d={path(s)}
                fill={near ? (focus && focus.key === s.key ? '#ffffff' : '#e9edf2') : !showCountries ? '#e9edf2' : st?.med != null ? colour(st.med) : '#e4e7ec'}
                fill-opacity={showCountries && !near && st && st.cities.length < 3 ? .45 : 1}
                class="land"
                onpointermove={e => hoverShape(e, s)} onclick={() => clickShape(s)} role="presentation"/>
            {/each}
            <path d={path(borders)} fill="none" stroke={near ? '#d0d5dd' : '#ffffff'} stroke-width=".6" vector-effect="non-scaling-stroke" pointer-events="none"/>
            {#if hoverKey}{@const hs = shapes.find(s => s.key === hoverKey)}{#if hs}<path d={path(hs)} fill="none" stroke={C.ink} stroke-opacity=".7" stroke-width="1" vector-effect="non-scaling-stroke" pointer-events="none"/>{/if}{/if}
            {#if focusShape && near}<path d={path(focusShape)} fill="none" stroke={C.ink} stroke-width="1.3" vector-effect="non-scaling-stroke" pointer-events="none"/>{/if}

            {#if showDensity}
              <g pointer-events="none" filter="url(#wm-blur)" opacity={near ? .15 : .8}>
                {#each density as c, i}
                  <path d={planar(c)} fill="#475467" fill-opacity=".08"/>
                {/each}
              </g>
            {/if}

            {#if showPoints && near}
              <g>
                {#each points as d (d.id)}
                  {@const v = d[metric]}
                  {@const r = (near ? 4.2 : 2) / t.k}
                  <circle cx={d.x} cy={d.y} r={r}
                    fill={v != null ? colour(v) : '#ffffff'}
                    stroke={v != null ? '#ffffff' : C.faint}
                    stroke-opacity={1}
                    stroke-width={(near ? .8 : .5) / t.k}
                    class="dot" class:faded={focus && near && d.iso_n3 !== focus.key}
                    onpointermove={e => hoverPoint(e, d)} onpointerleave={() => hoverCity = null}
                    onclick={e => { e.stopPropagation(); pickCity(d.id, false); }} role="presentation"/>
                {/each}
              </g>
            {/if}

            {#each comparedIds as id, i}{@const d = byId.get(id)}{#if d}
              <circle cx={d.x} cy={d.y} r={7.5 / t.k} fill="none" stroke={i ? C.faint : C.ink} stroke-width={2 / t.k} pointer-events="none"/>
            {/if}{/each}
            {#if city}<circle cx={city.x} cy={city.y} r={9.5 / t.k} fill="none" stroke={C.ink} stroke-width={1.6 / t.k} pointer-events="none"/>{/if}

            {#each [...labelled] as id}{@const d = byId.get(id)}{#if d}
              <text x={d.x + 10 / t.k} y={d.y - 7 / t.k} font-size={16 / t.k} stroke-width={4 / t.k} class="map-label">{d.city}</text>
            {/if}{/each}
            {#each minorLabels as d (d.id)}
              <text x={d.x + 8 / t.k} y={d.y + 4.5 / t.k} font-size={13.5 / t.k} stroke-width={3.5 / t.k} class="map-label minor">{d.city}</text>
            {/each}
          </g>
        </g>
      </svg>

      <div class="zoom-ctl">
        <button onclick={() => zoomBy(1.8)} aria-label="Zoom in">+</button>
        <button onclick={() => zoomBy(1 / 1.8)} aria-label="Zoom out">−</button>
        <button onclick={resetView} aria-label="Reset to world view">⤢</button>
      </div>

      <div class="legend">
        <div class="scale">
          <span>{near ? 'City' : 'Country median'} · {M.long}</span>
          <div class="bins">{#each colour.range() as c}<i style:background={c}></i>{/each}</div>
          <div class="bin-labels">{#each thresholds as th, i}<em style:left={`${(i + 1) / (thresholds.length + 1) * 100}%`}>{th}{M.unit}</em>{/each}</div>
        </div>
        <span class="hint">{near ? 'Dots show each city.' : 'Click a country to see its cities.'} Pinch or ⌘-scroll to zoom.</span>
      </div>
    </div>

    <aside class="card wm-panel" aria-live="polite">
      {#if city}
        <div class="blk">
          <span class="over">City</span>
          <h3>{city.city}</h3>
          <p class="sub">{city.country}</p>
          <div class="kv">
            <div class:on={metric === 'rent_burden'}><span>Rent / salary</span><b>{city.rent_burden != null ? f1(city.rent_burden) + '%' : '—'}</b></div>
            <div class:on={metric === 'purchase_multiple'}><span>Price / annual salary</span><b>{city.purchase_multiple != null ? f1(city.purchase_multiple) + '×' : '—'}</b></div>
            <div><span>Salary / month</span><b>US${f0(city.salary)}</b></div>
          </div>
          {#if city.rent_burden != null && city.purchase_multiple != null}
            <div class="two"><button class="btn" onclick={() => onCompare(city.id, 0)}>Compare as A</button><button class="btn ghost" onclick={() => onCompare(city.id, 1)}>as B</button></div>
          {/if}
          <button class="link" onclick={() => selectedCity = null}>Close</button>
        </div>
      {/if}

      {#if focus || selectedCountry}
        <div class="blk">
          <span class="over">Country</span>
          <h3>{focus?.country ?? selectedCountry}</h3>
          {#if focus}
            <p class="sub">{focus.cities.length} {focus.cities.length === 1 ? 'city' : 'cities'}{#if focusRank}{` · #${focusRank} of ${comparableCountries.length}`}{/if}</p>
            <div class="kv">
              <div class:on={metric === 'rent_burden'}><span>Median rent / salary</span><b>{focus.rent != null ? f1(focus.rent) + '%' : '—'}</b></div>
              <div class:on={metric === 'purchase_multiple'}><span>Median price / salary</span><b>{focus.buy != null ? f1(focus.buy) + '×' : '—'}</b></div>
            </div>
            {#if ranked.length > 1}
              <svg viewBox="0 0 280 40" class="strip" aria-label={`${ranked.length} cities in ${focus.country}`}>
                <line x1="10" x2="270" y1="16" y2="16" stroke={C.line} stroke-width="2"/>
                {#each ranked as d}
                  <circle cx={stripScale(d[metric])} cy="16" r={d.id === selectedCity || d.id === hoverCity ? 6.5 : 4.5} fill={colour(d[metric])} stroke="#fff" stroke-width="1.5"
                    onpointermove={e => hoverPoint(e, d)} onpointerleave={clearHover} onclick={() => pickCity(d.id)} role="presentation" class="dot"/>
                {/each}
                {#each stripScale.ticks(4) as tk}<text x={stripScale(tk)} y="38" text-anchor="middle" class="tk">{tk}{M.unit}</text>{/each}
              </svg>
            {/if}
            <ol class="list">
              {#each ranked as d}
                <li><button class:sel={d.id === selectedCity} onclick={() => pickCity(d.id)} onpointerenter={() => hoverCity = d.id} onpointerleave={() => hoverCity = null}>
                  <span class="nm">{d.city}</span>
                  <span class="bar"><i style:width={`${d[metric] / ranked[0][metric] * 100}%`} style:background={colour(d[metric])}></i></span>
                  <span class="vl">{M.fmt(d[metric])}</span>
                </button></li>
              {/each}
            </ol>
          {:else}
            <p class="sub">No cities from here in the 2022 data.</p>
          {/if}
          <button class="link" onclick={resetView}>Back to world</button>
        </div>
      {:else if !city}
        <div class="blk">
          <span class="over">World</span>
          <h3>{points.length} cities</h3>
          <p class="sub">{stats.size} countries. Click any country to explore.</p>
          <h4>Highest {M.label.toLowerCase()}</h4>
          <ol class="list">
            {#each globalRanked.slice(0, 5) as d}
              <li><button onclick={() => pickCity(d.id)}><span class="nm">{d.city} <em>{d.country}</em></span><span class="vl">{M.fmt(d[metric])}</span></button></li>
            {/each}
          </ol>
          <h4>Lowest</h4>
          <ol class="list">
            {#each globalRanked.slice(-5).reverse() as d}
              <li><button onclick={() => pickCity(d.id)}><span class="nm">{d.city} <em>{d.country}</em></span><span class="vl">{M.fmt(d[metric])}</span></button></li>
            {/each}
          </ol>
          <p class="fine">Extreme values are kept as published and may be reporting errors.</p>
        </div>
      {/if}
    </aside>
  </div>
</div>

<style>
  .wm-bar { display: flex; gap: 10px; flex-wrap: wrap; align-items: center; margin: 36px 0 14px; }
  .wm-search { margin-left: auto; width: 260px; }
  .wm-search .input { width: 100%; height: 38px; }
  .wm-grid { display: grid; grid-template-columns: minmax(0, 1fr) 300px; gap: 16px; align-items: start; }
  .wm-map { position: relative; padding: 10px; overflow: hidden; }
  .wm-map svg { cursor: grab; border-radius: 10px; }
  .wm-map svg:active { cursor: grabbing; }
  .land { cursor: pointer; transition: fill .4s; }
  .dot { cursor: pointer; transition: opacity .25s; }
  .dot.faded { opacity: .12; }
  .map-label { font-weight: 600; fill: #0b1220; paint-order: stroke; stroke: #fff; stroke-linejoin: round; pointer-events: none; }
  .map-label.minor { font-weight: 450; fill: #344054; }
  @media (prefers-reduced-motion: reduce) { .land, .dot { transition: none; } }

  .zoom-ctl { position: absolute; top: 20px; right: 20px; display: flex; flex-direction: column; border-radius: 10px; overflow: hidden; box-shadow: 0 1px 2px rgba(16,24,40,.06), 0 4px 12px -4px rgba(16,24,40,.12); border: 1px solid #eaecf0; }
  .zoom-ctl button { width: 34px; height: 34px; border: 0; border-bottom: 1px solid #eaecf0; background: #fff; cursor: pointer; font-size: 16px; color: #344054; }
  .zoom-ctl button:last-child { border-bottom: 0; }
  .zoom-ctl button:hover { background: #f8fafc; }

  .legend { display: flex; justify-content: space-between; align-items: end; gap: 16px; flex-wrap: wrap; padding: 14px 8px 4px; }
  .scale { width: min(340px, 100%); }
  .scale > span { font-size: 12px; color: #667085; font-weight: 500; }
  .bins { display: flex; height: 8px; margin-top: 8px; border-radius: 4px; overflow: hidden; }
  .bins i { flex: 1; }
  .bin-labels { position: relative; height: 16px; font-size: 11px; color: #98a2b3; font-variant-numeric: tabular-nums; }
  .bin-labels em { position: absolute; transform: translateX(-50%); top: 3px; font-style: normal; }
  .hint { font-size: 12px; color: #98a2b3; }

  .wm-panel { padding: 20px; font-size: 13px; max-height: 640px; overflow-y: auto; }
  .blk + .blk { border-top: 1px solid #eaecf0; margin-top: 18px; padding-top: 18px; }
  .over { font-size: 11px; font-weight: 600; letter-spacing: .06em; text-transform: uppercase; color: #98a2b3; }
  .wm-panel h3 { font-size: 24px; margin: 4px 0 2px; }
  .wm-panel h4 { font-size: 12px; font-weight: 600; color: #667085; margin: 18px 0 6px; }
  .sub { color: #667085; margin: 0 0 12px; font-size: 13px; }
  .kv { display: grid; gap: 2px; margin-bottom: 12px; }
  .kv div { display: flex; justify-content: space-between; padding: 7px 10px; border-radius: 8px; color: #667085; }
  .kv div.on { background: #f2f4f7; color: #0b1220; }
  .kv b { color: #0b1220; font-weight: 600; font-variant-numeric: tabular-nums; }
  .two { display: flex; gap: 8px; margin-bottom: 10px; }
  .two .btn { height: 36px; font-size: 13px; flex: 1; justify-content: center; }
  .strip { margin: 4px 0 8px; }
  .strip .tk { font-size: 10px; fill: #98a2b3; }
  .list { list-style: none; padding: 0; margin: 0 0 10px; max-height: 280px; overflow-y: auto; }
  .list button { width: 100%; display: grid; grid-template-columns: 1fr auto; gap: 10px; align-items: center; border: 0; background: none; padding: 7px 8px; border-radius: 8px; text-align: left; font-size: 13px; cursor: pointer; }
  .blk:not(:first-child) .list button, .list li button:has(.bar) { grid-template-columns: 100px 1fr 46px; }
  .list button:hover, .list button.sel { background: #f2f4f7; }
  .list em { font-style: normal; color: #98a2b3; font-size: 12px; }
  .nm { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .bar { height: 6px; background: #f2f4f7; border-radius: 3px; overflow: hidden; } .bar i { display: block; height: 100%; border-radius: 3px; }
  .vl { text-align: right; font-weight: 600; font-variant-numeric: tabular-nums; }
  .fine { font-size: 11.5px; color: #98a2b3; margin: 8px 0 0; }

  @media (max-width: 1000px) {
    .wm-grid { grid-template-columns: 1fr; }
    .wm-panel { max-height: none; }
    .wm-search { margin-left: 0; width: 100%; }
  }
  @media (max-width: 720px) { .zoom-ctl { top: 14px; right: 14px; } }
</style>
