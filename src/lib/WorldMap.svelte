<!--
  WorldMap — the project's innovative, linked view.

  Layers (bottom to top): ocean + graticule, countries shaded by the median of their
  sampled cities, and one dot per city. Semantic zoom: at world scale the colour lives in
  the countries and the dots are small neutral marks (how many cities, where); zoomed in,
  the dots grow and take the colour of their own value.

  The detail area (city · country · ranked list, or a world overview) sits under the map.

  Props
    cities           full city array from public/data/cities.json (needs lat/lon/iso_n3)
    selectedCountry  bindable; shared with Figure 2 (dataset country name)
    comparedIds      [A, B] city ids shown in Figure 1; ringed on the map
    onCompare(id,i)  ask the page to put city `id` into Figure 1 slot i (0 or 1)
    onPickCity(id)   tell the page a city was picked (shortlist)
-->
<script>
  import { onMount } from 'svelte';
  import { geoEqualEarth, geoPath, geoGraticule10, select, zoom as d3zoom, zoomIdentity,
    scaleThreshold, scaleLinear, quantile, median, max, format, interpolateRgbBasis, quantize, group } from 'd3';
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
  const shapePaths = shapes.map(s => path(s));
  const borderPath = path(borders);
  const gratPath = path(geoGraticule10());
  const reduceMotion = typeof window !== 'undefined' && window.matchMedia?.('(prefers-reduced-motion: reduce)').matches;
  const mod = typeof navigator !== 'undefined' && /Mac|iPhone|iPad/.test(navigator.platform) ? '⌘' : 'Ctrl';

  const f1 = format('.1f'), f0 = format(',.0f');
  const METRICS = {
    rent_burden: { label: 'Renting', long: 'Rent ÷ monthly salary', fmt: v => `${f1(v)}%`, unit: '%', ramp: RAMPS.rent_burden, dot: C.rent },
    purchase_multiple: { label: 'Buying', long: 'Price of 90 m² ÷ annual salary', fmt: v => `${f1(v)}×`, unit: '×', ramp: RAMPS.purchase_multiple, dot: C.buy }
  };
  const NO_DATA = '#e4e7ec', BASE_LAND = '#e9edf2';

  // ---------- UI state ----------
  let metric = $state('purchase_multiple');
  let showCountries = $state(true), showPoints = $state(true);
  let selectedCity = $state(null);
  let hoverKey = $state(null);       // country key under the pointer
  let hoverCity = $state(null);
  let query = $state(''), notFound = $state(false);
  let showAllFor = $state(null);     // country key whose full city list is expanded
  let t = $state(zoomIdentity);
  let mapW = $state(W);              // rendered width of the svg, for screen-pixel sizing
  let svgEl;

  const M = $derived(METRICS[metric]);
  const near = $derived(t.k >= 1.8);                 // semantic-zoom switch
  const dotColour = $derived(near || !showCountries); // who carries the colour: dots or countries
  const u = $derived(1 / (t.k * (mapW / W || 1)));   // one screen pixel in map units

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

  const focus = $derived(selectedCountry ? stats.get(keyByCountry.get(selectedCountry)) : null);
  const focusShape = $derived(selectedCountry ? shapes.findIndex(s => s.key === keyByCountry.get(selectedCountry) || s.properties.name === selectedCountry) : -1);
  const hoverShapeIdx = $derived(hoverKey ? shapes.findIndex(s => s.key === hoverKey) : -1);
  const city = $derived(selectedCity ? byId.get(selectedCity) : null);
  const ranked = $derived(focus ? focus.cities.filter(d => d[metric] != null).sort((a, b) => b[metric] - a[metric]) : []);
  const showAll = $derived(focus && showAllFor === focus.key);
  const LIST_N = 6;
  const listed = $derived(showAll ? ranked : ranked.slice(0, LIST_N));
  const cityRank = $derived(city ? ranked.findIndex(d => d.id === city.id) + 1 : 0);
  const globalRanked = $derived(points.filter(d => d[metric] != null).sort((a, b) => b[metric] - a[metric]));
  const globalMed = $derived(median(globalRanked, d => d[metric]));
  const comparableCountries = $derived([...stats.values()].filter(s => s.n >= 3 && s.med != null).sort((a, b) => b.med - a.med));
  const focusRank = $derived(focus ? comparableCountries.findIndex(s => s.key === focus.key) + 1 : 0);
  const stripScale = $derived(scaleLinear().domain([0, max(ranked, d => d[metric]) || 1]).nice().range([10, 310]));
  const options = $derived(points.map(d => `${d.city}, ${d.country}`).sort());

  // Legend caret: where the hovered country / city sits on the scale.
  const hoverVal = $derived(hoverCity ? byId.get(hoverCity)?.[metric] : hoverKey && !dotColour ? stats.get(hoverKey)?.med : null);
  const caret = $derived(hoverVal != null ? (thresholds.filter(th => hoverVal >= th).length + .5) / (thresholds.length + 1) : null);

  // ---------- zoom ----------
  // Plain wheel scrolls the page; ⌘/Ctrl + wheel (and trackpad pinch, which sets ctrlKey) zooms.
  const zoomer = d3zoom().scaleExtent([1, 14]).translateExtent([[0, 0], [W, H]])
    .filter(e => (e.type === 'wheel' ? e.ctrlKey || e.metaKey : !e.button))
    .on('zoom', e => { t = e.transform; hideTip(); });
  onMount(() => { select(svgEl).call(zoomer).on('dblclick.zoom', null); });

  function go(transform, ms = 850) {
    select(svgEl).transition().duration(reduceMotion ? 0 : ms).call(zoomer.transform, transform);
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
  const panBy = (dx, dy) => select(svgEl).transition().duration(reduceMotion ? 0 : 200).call(zoomer.translateBy, dx / t.k, dy / t.k);
  function resetView() { selectedCountry = null; selectedCity = null; query = ''; go(zoomIdentity); }
  function toCountry() { selectedCity = null; if (selectedCountry) zoomToCountry(selectedCountry); }
  function upOneLevel() { if (city) toCountry(); else if (selectedCountry || t.k > 1) resetView(); }

  function onKey(e) {
    const k = e.key;
    if (k === '+' || k === '=') zoomBy(1.8);
    else if (k === '-' || k === '_') zoomBy(1 / 1.8);
    else if (k === '0') go(zoomIdentity, 500);
    else if (k === 'Escape') upOneLevel();
    else if (k.startsWith('Arrow')) {
      const s = 60;
      panBy(k === 'ArrowLeft' ? s : k === 'ArrowRight' ? -s : 0, k === 'ArrowUp' ? s : k === 'ArrowDown' ? -s : 0);
    } else return;
    e.preventDefault();
  }

  // Follow selections made elsewhere on the page (Figure 2 dropdown / rows).
  let lastZoomed = null, primed = false; // keep the world view on first load
  $effect(() => {
    const name = selectedCountry;
    if (!primed) { primed = true; lastZoomed = name; return; }
    if (name === lastZoomed || !svgEl) return;
    lastZoomed = name;
    if (selectedCity && byId.get(selectedCity)?.country !== name) selectedCity = null;
    if (name) zoomToCountry(name); else go(zoomIdentity);
  });

  // ---------- interaction helpers ----------
  function hoverShape(e, s) {
    hoverKey = s.key; hoverCity = null;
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
    const q = query.trim().toLowerCase();
    if (!q) { notFound = false; return; }
    const d = points.find(p => `${p.city}, ${p.country}`.toLowerCase() === q) ?? points.find(p => p.city.toLowerCase() === q);
    notFound = !d;
    if (d) pickCity(d.id);
  }

  const labelled = $derived(new Set([selectedCity, hoverCity, ...comparedIds].filter(Boolean)));
  const slotOf = id => comparedIds.indexOf(id);
  // When zoomed in, label the largest values in view, skipping any label that would collide
  // (greedy placement in screen pixels; widths estimated from character count).
  const minorLabels = $derived.by(() => {
    if (t.k < 2.5 || !focus) return [];
    const s = mapW / W || 1, fs = 12, boxes = [];
    const scr = d => { const [x, y] = t.apply([d.x, d.y]); return [x * s, y * s]; };
    for (const id of labelled) { const d = byId.get(id); if (d) { const [x, y] = scr(d); boxes.push([x - 6, y - 22, x + 30 + d.city.length * 8, y + 6]); } }
    const out = [];
    const inView = points.filter(d => d[metric] != null && !labelled.has(d.id) && d.iso_n3 === focus.key)
      .map(d => [d, scr(d)]).filter(([, [x, y]]) => x > 0 && x < mapW && y > 0 && y < H * s)
      .sort((a, b) => b[0][metric] - a[0][metric]);
    for (const [d, [x, y]] of inView) {
      const b = [x - 4, y - fs * .6, x + 8 + d.city.length * fs * .58, y + fs * .6];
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
      <button class:on={showPoints} aria-pressed={showPoints} onclick={() => showPoints = !showPoints}>Cities</button>
    </div>
    <form class="wm-search" onsubmit={e => { e.preventDefault(); search(); }}>
      <label for="wm-search" class="visually-hidden">Find a city</label>
      <svg class="ico" viewBox="0 0 16 16" aria-hidden="true"><circle cx="7" cy="7" r="4.5" fill="none" stroke="currentColor" stroke-width="1.6"/><path d="M10.5 10.5L14 14" stroke="currentColor" stroke-width="1.6" stroke-linecap="round"/></svg>
      <input id="wm-search" class="input" class:bad={notFound} aria-invalid={notFound} list="wm-cities" placeholder="Find a city…"
        bind:value={query} onchange={search} oninput={() => notFound = false} autocomplete="off">
      <datalist id="wm-cities">{#each options as o}<option value={o}></option>{/each}</datalist>
    </form>
  </div>

  <div class="card wm-map" bind:clientWidth={mapW}>
    <!-- role="application": the map is a custom keyboard widget (+/− zoom, arrows pan, Esc goes up a level) -->
    <!-- svelte-ignore a11y_no_noninteractive_tabindex, a11y_no_noninteractive_element_interactions -->
    <svg bind:this={svgEl} viewBox={`0 0 ${W} ${H}`} role="application" tabindex="0"
      aria-label={`World map of ${points.length} cities. Countries shaded by median ${M.label.toLowerCase()} of their sampled cities. Plus and minus keys zoom, arrows pan, Escape goes back.`}
      onkeydown={onKey} onpointerleave={clearHover}>
      <defs><clipPath id="wm-clip"><rect width={W} height={H}/></clipPath></defs>
      <g clip-path="url(#wm-clip)">
        <rect width={W} height={H} fill="#f5f7fa" onclick={() => { selectedCountry = null; selectedCity = null; }} role="presentation"/>
        <g transform={t.toString()}>
          <path d={gratPath} fill="none" stroke="#e7ebf0" stroke-width=".6" vector-effect="non-scaling-stroke" pointer-events="none"/>
          <!-- Semantic zoom: at world scale colour lives in the countries; zoomed in, it moves to the city dots. -->
          {#each shapes as s, i (s.properties.name + s.id)}
            {@const st = stats.get(s.key)}
            <path d={shapePaths[i]}
              fill={dotColour ? (near && focus && focus.key === s.key ? '#ffffff' : BASE_LAND) : st?.med != null ? colour(st.med) : NO_DATA}
              fill-opacity={!dotColour && st && st.cities.length < 3 ? .45 : 1}
              class="land"
              onpointermove={e => hoverShape(e, s)} onclick={() => clickShape(s)} role="presentation"/>
          {/each}
          <path d={borderPath} fill="none" stroke={dotColour ? '#d0d5dd' : '#ffffff'} stroke-width=".6" vector-effect="non-scaling-stroke" pointer-events="none"/>
          {#if focusShape >= 0}<path d={shapePaths[focusShape]} fill="none" stroke={C.ink} stroke-width={near ? 1.3 : .6} stroke-opacity={near ? 1 : .55} vector-effect="non-scaling-stroke" pointer-events="none"/>{/if}
          {#if hoverShapeIdx >= 0}<path d={shapePaths[hoverShapeIdx]} fill="none" stroke={C.ink} stroke-opacity=".6" stroke-width="1" vector-effect="non-scaling-stroke" pointer-events="none"/>{/if}

          {#if showPoints}
            <!-- visible marks: neutral ink at world scale, coloured by value when zoomed in -->
            <g pointer-events="none" class="dots" class:world={!dotColour}>
              {#each points as d (d.id)}
                {@const v = d[metric]}
                {@const hot = d.id === hoverCity}
                <circle cx={d.x} cy={d.y}
                  r={(dotColour ? (near ? 4.5 : 2.6) : 1.6) * (hot ? 1.6 : 1) * u}
                  fill={!dotColour ? C.ink : v != null ? colour(v) : '#ffffff'}
                  fill-opacity={!dotColour && !hot ? .55 : 1}
                  stroke={dotColour && v == null ? C.faint : '#ffffff'}
                  stroke-opacity={dotColour ? 1 : .85}
                  stroke-width={(dotColour ? .9 : .6) * u}
                  class:faded={focus && near && d.iso_n3 !== focus.key}/>
              {/each}
            </g>
            <!-- invisible, slightly larger hit areas so small dots stay hoverable -->
            <g fill="transparent">
              {#each points as d (d.id)}
                <circle cx={d.x} cy={d.y} r={(near ? 7 : 4) * u} class="hit"
                  onpointermove={e => hoverPoint(e, d)} onpointerleave={() => hoverCity = null}
                  onclick={e => { e.stopPropagation(); pickCity(d.id, !near); }} role="presentation"/>
              {/each}
            </g>
          {/if}

          {#each comparedIds as id, i}{@const d = byId.get(id)}{#if d}
            <circle cx={d.x} cy={d.y} r={8 * u} fill="none" stroke={i ? C.muted : C.ink} stroke-width={2 * u} stroke-dasharray={i ? `${3 * u} ${2 * u}` : null} pointer-events="none"/>
          {/if}{/each}
          {#if city}<circle cx={city.x} cy={city.y} r={11 * u} fill="none" stroke={C.ink} stroke-width={1.5 * u} pointer-events="none" class="pulse"/>{/if}

          {#each [...labelled] as id (id)}{@const d = byId.get(id)}{#if d}
            {@const sl = slotOf(id)}
            <text x={d.x + 12 * u} y={d.y - 7 * u} font-size={14 * u} stroke-width={4 * u} class="map-label">{#if sl >= 0}<tspan class="slot">{sl ? 'B' : 'A'}</tspan>{' '}{/if}{d.city}</text>
          {/if}{/each}
          {#each minorLabels as d (d.id)}
            <text x={d.x + 8 * u} y={d.y + 4 * u} font-size={12 * u} stroke-width={3.5 * u} class="map-label minor">{d.city}</text>
          {/each}
        </g>
      </g>
    </svg>

    <!-- breadcrumb: where you are, click to go back up -->
    <nav class="crumbs" aria-label="Map level">
      <button onclick={resetView} class:cur={!selectedCountry && !city}>
        <svg viewBox="0 0 16 16" aria-hidden="true"><circle cx="8" cy="8" r="6" fill="none" stroke="currentColor" stroke-width="1.4"/><path d="M2 8h12M8 2c2 2 2 10 0 12M8 2c-2 2-2 10 0 12" fill="none" stroke="currentColor" stroke-width="1.2"/></svg>World
      </button>
      {#if selectedCountry}<span class="sep" aria-hidden="true">›</span><button onclick={toCountry} class:cur={!city}>{selectedCountry}</button>{/if}
      {#if city}<span class="sep" aria-hidden="true">›</span><span class="cur leaf" aria-current="location">{city.city}</span>{/if}
      {#if t.k > 1.05}<span class="zl">{t.k < 10 ? f1(t.k) : f0(t.k)}×</span>{/if}
    </nav>

    <div class="zoom-ctl" role="group" aria-label="Zoom">
      <button onclick={() => zoomBy(1.8)} aria-label="Zoom in" title="Zoom in (+)"><svg viewBox="0 0 16 16" aria-hidden="true"><path d="M8 3v10M3 8h10"/></svg></button>
      <button onclick={() => zoomBy(1 / 1.8)} aria-label="Zoom out" title="Zoom out (−)" disabled={t.k <= 1.001}><svg viewBox="0 0 16 16" aria-hidden="true"><path d="M3 8h10"/></svg></button>
      <button onclick={resetView} aria-label="Reset to world view" title="World view (0)" disabled={t.k <= 1.001 && !selectedCountry}><svg viewBox="0 0 16 16" aria-hidden="true"><path d="M3 6V3h3M13 6V3h-3M3 10v3h3M13 10v3h-3"/></svg></button>
    </div>

    <div class="legend" aria-label="Colour key">
      <span class="lg-title"><b>{dotColour ? 'City' : 'Country median'}</b> · {M.long}</span>
      <div class="bins">
        {#each colour.range() as c}<i style:background={c}></i>{/each}
        {#if caret != null}<span class="caret" style:left={`${caret * 100}%`}></span>{/if}
      </div>
      <div class="bin-labels">{#each thresholds as th, i}<em style:left={`${(i + 1) / (thresholds.length + 1) * 100}%`}>{th}{M.unit}</em>{/each}</div>
      {#if !dotColour}
        <div class="keys"><span><i class="sw nodata"></i>No cities sampled</span><span><i class="sw pale" style:background={colour.range()[3]}></i>Under 3 cities</span></div>
      {/if}
    </div>
    <span class="hint">Pinch or {mod} + scroll to zoom</span>
  </div>

  <!-- detail area -->
  <div class="card wm-detail" aria-live="polite">
    {#if selectedCountry}
      <section class="col">
        {#if city}
          <span class="over">City{#if cityRank}<em> · #{cityRank} of {ranked.length} in {city.country}</em>{/if}</span>
          <h3>{city.city}</h3>
          <div class="kv">
            <div class:on={metric === 'rent_burden'}><span><i style:background={C.rent}></i>Rent / salary</span><b>{city.rent_burden != null ? f1(city.rent_burden) + '%' : '—'}</b></div>
            <div class:on={metric === 'purchase_multiple'}><span><i style:background={C.buy}></i>Price / annual salary</span><b>{city.purchase_multiple != null ? f1(city.purchase_multiple) + '×' : '—'}</b></div>
            <div><span><i></i>Salary / month</span><b>US${f0(city.salary)}</b></div>
          </div>
          {#if city.rent_burden != null && city.purchase_multiple != null}
            <div class="slots">
              {#each ['A', 'B'] as lab, i}
                {@const set = comparedIds[i] === city.id}
                <button class="slot-btn" class:set aria-pressed={set} onclick={() => onCompare(city.id, i)}
                  title={set ? `${city.city} is city ${lab}` : comparedIds[i] ? `Replaces ${byId.get(comparedIds[i])?.city ?? 'current city'}` : null}>
                  {#if set}<svg viewBox="0 0 16 16" aria-hidden="true"><path d="M3.5 8.5l3 3 6-7"/></svg>City {lab}{:else}Set as city {lab}{/if}
                </button>
              {/each}
            </div>
          {:else}
            <p class="fine">Incomplete values: not comparable.</p>
          {/if}
        {:else}
          <span class="over">City</span>
          <div class="empty">
            <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 21s-6.5-5.6-6.5-11a6.5 6.5 0 0113 0C18.5 15.4 12 21 12 21z"/><circle cx="12" cy="10" r="2.2"/></svg>
            <p>{focus ? 'Pick a city on the map or in the list.' : 'No sampled cities here.'}</p>
          </div>
        {/if}
      </section>

      <section class="col">
        <span class="over">Country{#if focus && focusRank}<em>{` · #${focusRank} of ${comparableCountries.length}`}</em>{/if}</span>
        <h3>{focus?.country ?? selectedCountry}</h3>
        {#if focus}
          <p class="sub">{focus.cities.length} {focus.cities.length === 1 ? 'city' : 'cities'} sampled{#if focus.cities.length < 3}<span class="warn">few: read with care</span>{/if}</p>
          <div class="kv">
            <div class:on={metric === 'rent_burden'}><span><i style:background={C.rent}></i>Median rent / salary</span><b>{focus.rent != null ? f1(focus.rent) + '%' : '—'}</b></div>
            <div class:on={metric === 'purchase_multiple'}><span><i style:background={C.buy}></i>Median price / salary</span><b>{focus.buy != null ? f1(focus.buy) + '×' : '—'}</b></div>
          </div>
          {#if ranked.length > 1}
            <svg viewBox="0 0 320 40" class="strip" aria-label={`${ranked.length} cities in ${focus.country}, ${M.label.toLowerCase()}`}>
              <line x1="10" x2="310" y1="15" y2="15" stroke={C.line} stroke-width="2" stroke-linecap="round"/>
              {#each [...ranked].reverse() as d (d.id)}
                <circle cx={stripScale(d[metric])} cy="15" r={d.id === selectedCity || d.id === hoverCity ? 6.5 : 4.5} fill={colour(d[metric])} stroke={d.id === selectedCity ? C.ink : '#fff'} stroke-width="1.5"
                  onpointermove={e => hoverPoint(e, d)} onpointerleave={clearHover} onclick={() => pickCity(d.id)} role="presentation" class="sdot"/>
              {/each}
              {#each stripScale.ticks(4) as tk}<text x={stripScale(tk)} y="37" text-anchor="middle" class="tk">{tk}{M.unit}</text>{/each}
            </svg>
          {/if}
          <p class="fine">Median of sampled cities, not a national figure.</p>
        {:else}
          <p class="sub">No cities from here in the 2022 data.</p>
        {/if}
      </section>

      <section class="col">
        {#if ranked.length}
          <span class="over">{ranked.length} {ranked.length === 1 ? 'city' : 'cities'} · {M.label}</span>
          <ol class="list" class:scroll={showAll}>
            {#each listed as d, i (d.id)}
              <li><button class:sel={d.id === selectedCity} class:hov={d.id === hoverCity} onclick={() => pickCity(d.id)} onpointerenter={() => hoverCity = d.id} onpointerleave={() => hoverCity = null}>
                <span class="rk">{i + 1}</span>
                <span class="nm">{d.city}{#if slotOf(d.id) >= 0}<b class="ab">{slotOf(d.id) ? 'B' : 'A'}</b>{/if}</span>
                <span class="bar"><i style:width={`${d[metric] / ranked[0][metric] * 100}%`} style:background={colour(d[metric])}></i></span>
                <span class="vl">{M.fmt(d[metric])}</span>
              </button></li>
            {/each}
          </ol>
          {#if ranked.length > LIST_N}
            <button class="link more" onclick={() => showAllFor = showAll ? null : focus.key}>{showAll ? 'Show fewer' : `Show all ${ranked.length}`}</button>
          {/if}
        {:else}
          <span class="over">Cities</span>
          <p class="sub">Nothing to rank.</p>
        {/if}
      </section>
    {:else}
      <section class="col">
        <span class="over">World</span>
        <h3>{points.length} cities</h3>
        <p class="sub">{stats.size} countries · click one to explore</p>
        {#if globalMed != null}
          <div class="kv"><div class="on"><span><i style:background={M.dot}></i>Median city · {M.label.toLowerCase()}</span><b>{M.fmt(globalMed)}</b></div></div>
        {/if}
        <p class="fine">Extreme values are kept as published; some may be reporting errors.</p>
      </section>
      {#each [['Highest', globalRanked.slice(0, 5)], ['Lowest', globalRanked.slice(-5).reverse()]] as [title, list]}
        <section class="col">
          <span class="over">{title} · {M.label}</span>
          <ol class="list">
            {#each list as d, i (d.id)}
              <li><button onclick={() => pickCity(d.id)} onpointerenter={() => hoverCity = d.id} onpointerleave={() => hoverCity = null}>
                <span class="rk">{title === 'Highest' ? i + 1 : globalRanked.length - i}</span>
                <span class="nm">{d.city} <em>{d.country}</em></span>
                <span class="sw" style:background={colour(d[metric])}></span>
                <span class="vl">{M.fmt(d[metric])}</span>
              </button></li>
            {/each}
          </ol>
        </section>
      {/each}
    {/if}
  </div>
</div>

<style>
  .wm-bar { display: flex; gap: 10px; flex-wrap: wrap; align-items: center; margin: 36px 0 14px; }
  .wm-search { margin-left: auto; width: 280px; position: relative; }
  .wm-search .ico { position: absolute; left: 12px; top: 50%; width: 14px; height: 14px; transform: translateY(-50%); color: #98a2b3; pointer-events: none; }
  .wm-search .input { width: 100%; height: 38px; padding-left: 34px; border-radius: 999px; transition: border-color .15s, box-shadow .15s; }
  .wm-search .input:focus { outline: none; border-color: #2f6bff; box-shadow: 0 0 0 4px rgba(47, 107, 255, .12); }
  .wm-search .input.bad { border-color: #f04438; box-shadow: 0 0 0 4px rgba(240, 68, 56, .1); }

  /* ---------- map ---------- */
  .wm-map { position: relative; overflow: hidden; }
  .wm-map > svg { cursor: grab; border-radius: 16px; }
  .wm-map > svg:active { cursor: grabbing; }
  .wm-map > svg:focus-visible { outline: 2px solid #2f6bff; outline-offset: -2px; border-radius: 16px; }
  .land { cursor: pointer; transition: fill .45s ease; }
  .dots circle { transition: fill .35s ease, opacity .25s; }
  .dots .faded { opacity: .12; }
  .hit { cursor: pointer; }
  .map-label { font-weight: 600; fill: #0b1220; paint-order: stroke; stroke: #fff; stroke-linejoin: round; pointer-events: none; letter-spacing: -.01em; }
  .map-label.minor { font-weight: 450; fill: #344054; }
  .map-label .slot { font-weight: 700; fill: #2f6bff; }
  .pulse { animation: pulse 1.8s ease-out 2; transform-box: fill-box; transform-origin: center; }
  @keyframes pulse { 0% { opacity: 1; } 50% { opacity: .35; } 100% { opacity: 1; } }
  @media (prefers-reduced-motion: reduce) { .land, .dots circle { transition: none; } .pulse { animation: none; } }

  .crumbs, .zoom-ctl, .legend, .hint { position: absolute; background: rgba(255, 255, 255, .88); backdrop-filter: saturate(180%) blur(8px);
    border: 1px solid #eaecf0; box-shadow: 0 1px 2px rgba(16, 24, 40, .05), 0 6px 16px -8px rgba(16, 24, 40, .14); }

  .crumbs { top: 14px; left: 14px; display: flex; align-items: center; gap: 2px; padding: 3px; border-radius: 999px; font-size: 12.5px; max-width: calc(100% - 90px); }
  .crumbs button, .crumbs .leaf { border: 0; background: none; padding: 4px 9px; border-radius: 999px; color: #667085; font-weight: 500; cursor: pointer;
    display: inline-flex; align-items: center; gap: 6px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .crumbs button:hover { background: #f2f4f7; color: #0b1220; }
  .crumbs .cur { color: #0b1220; font-weight: 600; }
  .crumbs .leaf { cursor: default; }
  .crumbs svg { width: 13px; height: 13px; flex: none; }
  .crumbs .sep { color: #d0d5dd; }
  .crumbs .zl { margin: 0 6px 0 4px; padding: 1px 7px; border-radius: 999px; background: #f2f4f7; color: #667085; font-size: 11px; font-weight: 600; font-variant-numeric: tabular-nums; }

  .zoom-ctl { top: 14px; right: 14px; display: flex; flex-direction: column; border-radius: 12px; overflow: hidden; }
  .zoom-ctl button { width: 34px; height: 34px; border: 0; border-bottom: 1px solid #eaecf0; background: transparent; cursor: pointer; color: #344054; display: grid; place-items: center; }
  .zoom-ctl button:last-child { border-bottom: 0; }
  .zoom-ctl button:hover:not(:disabled) { background: #f2f4f7; color: #0b1220; }
  .zoom-ctl button:disabled { color: #d0d5dd; cursor: default; }
  .zoom-ctl button:focus-visible { outline: 2px solid #2f6bff; outline-offset: -2px; border-radius: 0; }
  .zoom-ctl svg { width: 14px; height: 14px; fill: none; stroke: currentColor; stroke-width: 1.7; stroke-linecap: round; stroke-linejoin: round; }

  .legend { left: 14px; bottom: 14px; width: 300px; padding: 10px 14px 9px; border-radius: 12px; }
  .lg-title { display: block; font-size: 11.5px; color: #667085; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .lg-title b { color: #0b1220; font-weight: 600; }
  .bins { position: relative; display: flex; gap: 2px; height: 8px; margin-top: 8px; }
  .bins i { flex: 1; transition: background .45s ease; }
  .bins i:first-child { border-radius: 4px 0 0 4px; } .bins i:last-child { border-radius: 0 4px 4px 0; }
  .caret { position: absolute; top: -4px; width: 2px; height: 16px; margin-left: -1px; border-radius: 1px; background: #0b1220; box-shadow: 0 0 0 2px #fff; transition: left .15s ease; }
  .bin-labels { position: relative; height: 15px; font-size: 10.5px; color: #98a2b3; font-variant-numeric: tabular-nums; }
  .bin-labels em { position: absolute; transform: translateX(-50%); top: 3px; font-style: normal; }
  .keys { display: flex; gap: 14px; margin-top: 4px; font-size: 11px; color: #667085; }
  .keys span { display: inline-flex; align-items: center; gap: 6px; }
  .sw { width: 10px; height: 10px; border-radius: 3px; display: inline-block; flex: none; }
  .sw.nodata { background: #e4e7ec; } .sw.pale { opacity: .45; }

  .hint { right: 14px; bottom: 14px; padding: 4px 10px; border-radius: 999px; font-size: 11.5px; color: #98a2b3; box-shadow: none; }

  /* ---------- detail area ---------- */
  .wm-detail { margin-top: 12px; display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); font-size: 13px; }
  .col { padding: 20px 22px; min-width: 0; }
  .col + .col { border-left: 1px solid #eaecf0; }
  .over { display: block; font-size: 11px; font-weight: 600; letter-spacing: .06em; text-transform: uppercase; color: #98a2b3; }
  .over em { font-style: normal; letter-spacing: .02em; text-transform: none; font-weight: 500; }
  .col h3 { font-size: 22px; margin: 6px 0 4px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .sub { color: #667085; margin: 0 0 12px; font-size: 13px; }
  .warn { margin-left: 8px; padding: 1px 8px; border-radius: 999px; background: #fff4ed; color: #c4320a; font-size: 11.5px; font-weight: 500; }
  .kv { display: grid; gap: 2px; margin: 10px 0 12px; }
  .kv div { display: flex; justify-content: space-between; align-items: center; gap: 10px; padding: 6px 10px; border-radius: 8px; color: #667085; transition: background .2s; }
  .kv div.on { background: #f5f7fa; color: #0b1220; }
  .kv span { display: inline-flex; align-items: center; gap: 8px; }
  .kv span i { width: 6px; height: 6px; border-radius: 50%; background: #d0d5dd; }
  .kv b { color: #0b1220; font-weight: 600; font-variant-numeric: tabular-nums; }

  .slots { display: grid; grid-template-columns: 1fr 1fr; gap: 8px; }
  .slot-btn { height: 36px; border-radius: 999px; border: 1px solid #d0d5dd; background: #fff; font-size: 13px; font-weight: 550; color: #0b1220; cursor: pointer;
    display: inline-flex; align-items: center; justify-content: center; gap: 6px; transition: background .15s, border-color .15s, color .15s; white-space: nowrap; }
  .slot-btn:hover { background: #f8fafc; border-color: #98a2b3; }
  .slot-btn:first-child:not(.set) { background: #0b1220; border-color: #0b1220; color: #fff; }
  .slot-btn:first-child:not(.set):hover { background: #1d2939; }
  .slot-btn.set { background: #ecfdf3; border-color: #abefc6; color: #067647; cursor: default; }
  .slot-btn svg { width: 14px; height: 14px; fill: none; stroke: currentColor; stroke-width: 2; stroke-linecap: round; stroke-linejoin: round; }

  .empty { display: flex; align-items: center; gap: 12px; margin-top: 14px; padding: 16px; border: 1px dashed #d0d5dd; border-radius: 12px; color: #98a2b3; }
  .empty svg { width: 22px; height: 22px; flex: none; fill: none; stroke: currentColor; stroke-width: 1.5; }
  .empty p { margin: 0; font-size: 13px; color: #667085; }

  .strip { margin: 2px 0 4px; }
  .strip .tk { font-size: 10px; fill: #98a2b3; }
  .sdot { cursor: pointer; transition: fill .35s ease; }

  .list { list-style: none; padding: 0; margin: 8px 0 0; }
  .list.scroll { max-height: 236px; overflow-y: auto; overscroll-behavior: contain; padding-right: 4px; }
  .list button { width: 100%; display: grid; grid-template-columns: 18px minmax(0, 1fr) auto 46px; gap: 10px; align-items: center; border: 0; background: none;
    padding: 6px 8px; border-radius: 8px; text-align: left; font-size: 13px; cursor: pointer; }
  .list button:has(.bar) { grid-template-columns: 18px minmax(0, 104px) minmax(0, 1fr) 46px; }
  .list button:hover, .list button.hov, .list button.sel { background: #f5f7fa; }
  .list button.sel { box-shadow: inset 2px 0 0 #0b1220; }
  .rk { font-size: 11px; color: #98a2b3; font-variant-numeric: tabular-nums; text-align: right; }
  .list em { font-style: normal; color: #98a2b3; font-size: 12px; }
  .nm { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .ab { margin-left: 6px; padding: 0 5px; border-radius: 4px; background: #e8efff; color: #2f6bff; font-size: 10px; font-weight: 700; vertical-align: 1px; }
  .bar { height: 6px; background: #f2f4f7; border-radius: 3px; overflow: hidden; }
  .bar i { display: block; height: 100%; border-radius: 3px; transition: width .35s ease, background .35s ease; }
  .vl { text-align: right; font-weight: 600; font-variant-numeric: tabular-nums; }
  .more { margin: 8px 0 0 8px; font-size: 12.5px; }
  .fine { font-size: 11.5px; color: #98a2b3; margin: 8px 0 0; }

  @media (max-width: 1000px) {
    .wm-search { margin-left: 0; width: 100%; }
  }
  @media (max-width: 720px) {
    .wm-detail { grid-template-columns: 1fr; }
    .col + .col { border-left: 0; border-top: 1px solid #eaecf0; }
    .legend { position: static; width: auto; margin: 0 10px 10px; box-shadow: none; }
    .hint { display: none; }
    .crumbs { top: 10px; left: 10px; font-size: 12px; }
    .zoom-ctl { top: 10px; right: 10px; }
  }
</style>
