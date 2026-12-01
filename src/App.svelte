<script>
  /*
   * Two ways to call a city home: CSC316 final project
   * Xuanang Ren, Yibo Sun, Harris Ahmed
   *
   * Single-page data story:
   *   01 Two-city comparison: rent burden vs purchase multiple (linked to the map)
   *   02 Within-country spread: P90/P10 per country (country selection shared with the map)
   *   03 World map (lib/WorldMap.svelte): the innovative view, with semantic zoom
   *   04 Shortlist (lib/RentRanking, RentPeers, CentreOutside), all driven by one shared city
   *   05 Takeaway, then method notes and credits
   * Hero: lib/HeroScatter.svelte. Inline A-vs-B panels: lib/ComparePanel.svelte (same state as Figure 1).
   * Data: public/data/*.json, produced by scripts/prepare_data.py.
   */
  import { onMount } from 'svelte';
  import { Tween } from 'svelte/motion';
  import { cubicOut } from 'svelte/easing';
  import { slide } from 'svelte/transition';
  import { json, scaleLinear, scaleBand, max, format } from 'd3';
  import WorldMap from './lib/WorldMap.svelte';
  import RentRanking from './lib/RentRanking.svelte';
  import RentPeers from './lib/RentPeers.svelte';
  import CentreOutside from './lib/CentreOutside.svelte';
  import Tip from './lib/Tip.svelte';
  import ComparePanel from './lib/ComparePanel.svelte';
  import HeroScatter from './lib/HeroScatter.svelte';
  import CountUp from './lib/CountUp.svelte';
  import { reveal, reducedMotion } from './lib/reveal.js';
  import { showTip, hideTip } from './lib/tip.svelte.js';
  import { C } from './lib/palette.js';

  // ---- data ----
  let cities = $state([]), countries = $state([]), audit = $state(null), error = $state('');
  onMount(async () => {
    try {
      [cities, countries, audit] = await Promise.all(['cities', 'countries', 'audit'].map(n => json(`${import.meta.env.BASE_URL}data/${n}.json`)));
    } catch (e) { error = 'The data could not be loaded. Serve the site over HTTP and reload.'; console.error(e); }
  });

  // ---- shared state: this is what links the views ----
  let first = $state('Japan|Tokyo'), second = $state('United States|Chicago');  // Figure 1 (map can set)
  let selectedCountry = $state('Canada');                                       // Figure 2 ↔ map
  let focusCity = $state('Canada|Toronto'), cityQuery = $state('');             // shortlist ↔ map
  let revealed = $state(false), order = $state('gap');

  const f1 = format('.1f'), f2 = format('.2f'), money = format(',.0f');
  const source = 'https://github.com/yiboooooooo/numbeo-scraper/blob/main/data/kaggle_cost_of_living_2022.csv';
  const go = id => document.getElementById(id)?.scrollIntoView({ behavior: reducedMotion() ? 'auto' : 'smooth' });
  const still = reducedMotion();

  // ---- Figure 1 ----
  const valid = $derived(cities.filter(d => d.rent_burden != null && d.purchase_multiple != null)
    .sort((a, b) => a.city.localeCompare(b.city) || a.country.localeCompare(b.country)));
  const pair = $derived([first, second].map(id => cities.find(d => d.id === id)).filter(Boolean));
  const example = $derived(first === 'Japan|Tokyo' && second === 'United States|Chicago');
  const BX0 = 120, BX1 = 470;
  const rentX = $derived(scaleLinear().domain([0, Math.max(50, max(pair, d => d.rent_burden) || 50)]).nice().range([BX0, BX1]));
  const buyX = $derived(scaleLinear().domain([0, Math.max(25, max(pair, d => d.purchase_multiple) || 25)]).nice().range([BX0, BX1]));
  const ratio = $derived(pair.length === 2 ? Math.max(pair[0].purchase_multiple, pair[1].purchase_multiple) / Math.min(pair[0].purchase_multiple, pair[1].purchase_multiple) : 1);
  const pricier = $derived(pair.length === 2 ? (pair[0].purchase_multiple >= pair[1].purchase_multiple ? pair[0] : pair[1]) : null);
  function reset() { first = 'Japan|Tokyo'; second = 'United States|Chicago'; revealed = false; }
  // Compare without moving the page: the map and shortlist show an inline panel (same state).
  let mapCmp = $state(false), listCmp = $state(false), cmpSlot = $state(null), cmpNonce = $state(0);
  function compareFromMap(id, slot) {
    if (slot === 0) { if (id === second) second = first; first = id; } else { if (id === first) first = second; second = id; }
    revealed = mapCmp = true; cmpSlot = slot; cmpNonce++;
  }
  function compareFocus() {
    if (focusCity === second) second = first;
    first = focusCity; revealed = listCmp = true; cmpSlot = 0; cmpNonce++;
  }
  // Bars glide when the pair changes; buying grows from zero on reveal.
  const bars = Tween.of(() => [rentX.domain()[1], buyX.domain()[1],
    ...[0, 1].flatMap(i => [pair[i]?.rent_burden ?? 0, revealed ? pair[i]?.purchase_multiple ?? 0 : 0])],
  { duration: still ? 0 : 700, easing: cubicOut });
  const rentXT = $derived(scaleLinear().domain([0, bars.current[0]]).range([BX0, BX1]));
  const buyXT = $derived(scaleLinear().domain([0, bars.current[1]]).range([BX0, BX1]));
  const short = s => s.length > 14 ? s.slice(0, 13) + '…' : s;

  // ---- Figure 2 ----
  const sorted = $derived([...countries].sort((a, b) => order === 'name' ? a.country.localeCompare(b.country)
    : order === 'buy' ? b.buy_spread - a.buy_spread : (b.buy_spread - b.rent_spread) - (a.buy_spread - a.rent_spread)));
  const RH = 32;
  const spreadX = $derived(scaleLinear().domain([1, Math.max(5, max(countries, d => Math.max(d.rent_spread, d.buy_spread)) || 5)]).nice().range([230, 680]));
  const rowY = $derived(scaleBand().domain(sorted.map(d => d.country)).range([40, 40 + sorted.length * RH]));
  const chosen = $derived(countries.find(d => d.country === selectedCountry));

  // ---- shortlist ----
  const focusRec = $derived(cities.find(d => d.id === focusCity));
  function pickFocus() {
    const d = cities.find(c => `${c.city}, ${c.country}`.toLowerCase() === cityQuery.trim().toLowerCase());
    if (d) { focusCity = d.id; cityQuery = ''; }
  }
  const nCountries = $derived(new Set(cities.map(d => d.country)).size);

  // ---- nav: active section + scroll progress ----
  const NAV = [['comparison', 'Compare'], ['countries', 'Countries'], ['map', 'Map'], ['shortlist', 'Shortlist'], ['methods', 'Method']];
  let active = $state(''), progress = $state(0);
  $effect(() => {
    if (!audit || typeof IntersectionObserver === 'undefined') return;
    const io = new IntersectionObserver(es => { for (const e of es) if (e.isIntersecting) active = e.target.dataset.nav ?? e.target.id; },
      { rootMargin: '-40% 0px -55% 0px' });
    document.querySelectorAll('main > header, main > section').forEach(el => io.observe(el));
    return () => io.disconnect();
  });
  onMount(() => {
    let raf = 0;
    const on = () => { if (raf) return; raf = requestAnimationFrame(() => {
      raf = 0; const h = document.documentElement.scrollHeight - innerHeight; progress = h > 0 ? Math.min(1, scrollY / h) : 0;
    }); };
    on(); addEventListener('scroll', on, { passive: true }); addEventListener('resize', on);
    return () => { removeEventListener('scroll', on); removeEventListener('resize', on); cancelAnimationFrame(raf); };
  });
  const pop = (node) => slide(node, { duration: still ? 0 : 320, easing: cubicOut });
</script>

<svelte:head><title>Two ways to call a city home</title></svelte:head>

<div class="nav">
  <div class="wrap">
    <a href="#top" class="logo" aria-label="Back to top">
      <svg viewBox="0 0 32 32" aria-hidden="true"><rect width="32" height="32" rx="8" fill={C.ink}/><path d="M8 16l8-7 8 7v8H8z" fill={C.buy}/><rect x="14" y="18" width="4" height="6" fill={C.ink}/></svg>
      City / Home
    </a>
    <nav aria-label="Sections">
      {#each NAV as [id, label]}<a href={`#${id}`} class:on={active === id} aria-current={active === id ? 'location' : undefined}>{label}</a>{/each}
    </nav>
    <span class="pill"><i class="live" aria-hidden="true"></i>2022 data</span>
  </div>
  <div class="progress" style:transform={`scaleX(${progress})`} aria-hidden="true"></div>
</div>

<main id="top">
  <header class="hero" data-nav="">
    <div class="wrap">
      <div class="hero-grid">
        <div class="hero-copy">
          <span class="eyebrow"><b>CSC316</b> A data story by Xuanang Ren, Yibo Sun &amp; Harris Ahmed</span>
          <h1>Two ways to call a city <span>home.</span></h1>
          <p class="lead">Rent looks similar in plenty of cities. <strong>Buying rarely does.</strong></p>
          <div class="cta">
            <a class="btn" href="#comparison">Start the story <span aria-hidden="true">↓</span></a>
            <a class="btn ghost" href="#map">Jump to the map</a>
          </div>
        </div>
        <div class="card hero-viz">
          <div class="hv-top">
            <span class="hv-title">Similar rent, very different buying</span>
            <span class="hv-key"><i style:background={C.ink}></i>Tokyo · Chicago</span>
          </div>
          <HeroScatter {cities}/>
        </div>
      </div>
      <div class="stats">
        <div><b><CountUp value={cities.length || 923}/></b><span>cities</span></div>
        <div><b><CountUp value={nCountries || 146}/></b><span>countries</span></div>
        <div><b><CountUp value={2} duration={600}/></b><span>questions: rent and buy</span></div>
        <div><b><CountUp value={6} duration={900}/></b><span>linked views</span></div>
      </div>
    </div>
  </header>

  {#if error}<p class="error" role="alert">{error}</p>
  {:else if !audit}<p class="loading" role="status">Loading 2022 city data…</p>
  {:else}

  <!-- 01: two-city comparison -->
  <section id="comparison">
    <div class="wrap">
      <div class="sec-head" use:reveal>
        <span class="eyebrow"><b>01</b> The comparison</span>
        <h2>Same rent burden.<br>Different future.</h2>
        <p class="lead">
          {#if example}In Tokyo and Chicago, rent takes about <strong>40%</strong> of the average salary. What about buying?
          {:else if pair.length === 2}{pair[0].city}: <strong>{f1(pair[0].rent_burden)}%</strong> of salary on rent. {pair[1].city}: <strong>{f1(pair[1].rent_burden)}%</strong>.{/if}
        </p>
      </div>

      <div class="toolbar">
        <label class="field">City A<select bind:value={first} onchange={() => revealed = true}>{#each valid as d}<option value={d.id}>{d.city}, {d.country}</option>{/each}</select></label>
        <span class="vs">vs</span>
        <label class="field">City B<select bind:value={second} onchange={() => revealed = true}>{#each valid as d}<option value={d.id}>{d.city}, {d.country}</option>{/each}</select></label>
        {#if !example}<button class="link" style="align-self:center" onclick={reset}>Reset to Tokyo vs Chicago</button>{/if}
      </div>

      <div class="duo" use:reveal={80}>
        {#each [['rent', 'Renting', 'Rent ÷ monthly salary', rentXT, 'rent_burden', v => `${f1(v)}%`, 0], ['buy', 'Buying', '90 m² price ÷ annual salary', buyXT, 'purchase_multiple', v => `${f1(v)}×`, 1]] as [k, title, sub, x, field, fmt, off]}
          <article class="card panel">
            <header><div><span class="tag {k}">{title}</span><p class="sub">{sub}</p></div></header>
            {#if k === 'rent' || revealed}
              <svg viewBox="0 0 520 170" role="img" aria-label={`${title}: ${pair.map(d => `${d.city} ${fmt(d[field])}`).join(', ')}`}>
                {#each x.ticks(5) as t}<line x1={x(t)} x2={x(t)} y1="12" y2="138" class="gridline"/><text x={x(t)} y="158" text-anchor="middle" class="tick">{k === 'rent' ? `${t}%` : `${t}×`}</text>{/each}
                {#each pair as d, i}
                  {@const y = 26 + i * 58}
                  {@const v = bars.current[2 + i * 2 + off]}
                  <g role="graphics-symbol" aria-label={`${d.city} ${fmt(d[field])}`}
                    onpointermove={e => showTip(e, `${d.city}, ${d.country}`, k === 'rent'
                      ? [`Rent <b>${f1(d.rent_burden)}%</b> of monthly salary`, `Rent US$${money(d.rent_c)} · salary US$${money(d.salary)}`]
                      : [`Price <b>${f1(d.purchase_multiple)}×</b> annual salary`, `US$${money(d.price_m2_c)}/m² × 90 m²`])}
                    onpointerleave={hideTip}>
                    <text x={BX0 - 12} y={y + 22} text-anchor="end" class="bar-label">{short(d.city)}</text>
                    <rect x={BX0} y={y} width={Math.max(2, x(v) - BX0)} height="36" rx="6"
                      fill={k === 'rent' ? (i ? C.rentSoft : C.rent) : (i ? C.buySoft : C.buy)}/>
                    <text x={x(v) + 10} y={y + 23} class="bar-value">{fmt(v)}</text>
                  </g>
                {/each}
              </svg>
            {:else}
              <div class="locked"><div><p>Similar rent. Is buying similar too?</p><button class="btn" onclick={() => revealed = true}>Reveal buying</button></div></div>
            {/if}
          </article>
        {/each}
      </div>

      {#if revealed && pair.length === 2}
        <div class="insight" aria-live="polite">
          <span class="big">{f1(ratio)}×</span>
          <p>Buying in <strong>{pricier.city}</strong> costs {f1(ratio)} times as much, relative to local salary.{#if example}{' '}Yet the rent burden is almost identical.{/if}</p>
        </div>
      {/if}
      <div class="foot">
        <span class="small">City averages, not matched properties. The panels use different units.</span>
        <details class="table"><summary>View as table</summary><div class="table-scroll"><table>
          <thead><tr><th>City</th><th>Rent / salary</th><th>Price / annual salary</th></tr></thead>
          <tbody>{#each pair as d}<tr><th>{d.city}, {d.country}</th><td>{f1(d.rent_burden)}%</td><td>{revealed ? `${f2(d.purchase_multiple)}×` : '—'}</td></tr>{/each}</tbody>
        </table></div></details>
      </div>
    </div>
  </section>

  <!-- 02: within-country spread -->
  <section id="countries">
    <div class="wrap">
      <div class="sec-head" use:reveal>
        <span class="eyebrow"><b>02</b> Within countries</span>
        <h2>The city matters more<br>when you buy.</h2>
        <p class="lead">How much do cities in the same country differ? For buying, far more than for renting.</p>
      </div>

      <div class="split" use:reveal={80}>
        <aside class="card side">
          <div class="kpi"><b class="num">{audit.buy_wider_p90p10}<small>/{audit.countries_plotted}</small></b><p>countries where home prices vary more between cities than rents do.</p></div>
          <label class="field">Country<select bind:value={selectedCountry}>
            {#if !chosen}<option value={selectedCountry}>{selectedCountry ?? 'Choose…'}</option>{/if}
            {#each [...countries].sort((a, b) => a.country.localeCompare(b.country)) as d}<option value={d.country}>{d.country}</option>{/each}
          </select></label>
          <div class="detail" aria-live="polite">
            {#if chosen}
              <h3>{chosen.country}</h3>
              <dl>
                <div><dt>Cities</dt><dd>{chosen.n}</dd></div>
                <div><dt style="color:var(--rent)">Rent spread</dt><dd>{f2(chosen.rent_spread)}×</dd></div>
                <div><dt style="color:#d9431a">Buying spread</dt><dd>{f2(chosen.buy_spread)}×</dd></div>
              </dl>
            {:else}<h3>{selectedCountry}</h3><p class="small">Fewer than 10 matched cities, so it isn't in this chart.</p>{/if}
          </div>
          <p class="small">Spread = 90th ÷ 10th percentile city. <b>3×</b> means a high-end city's ratio is three times a low-end city's.</p>
        </aside>

        <article class="card chart">
          <div class="chart-top">
            <div class="key"><span><i style="background:var(--rent);border-radius:50%"></i>Renting</span><span><i style="background:var(--buy);border-radius:2px"></i>Buying</span></div>
            <div class="seg" role="radiogroup" aria-label="Sort countries">
              {#each [['gap', 'Biggest gap'], ['buy', 'Buying spread'], ['name', 'A–Z']] as [k, l]}<button role="radio" aria-checked={order === k} class:on={order === k} onclick={() => order = k}>{l}</button>{/each}
            </div>
          </div>
          <div class="scroll-x">
            <svg class="wide" viewBox={`0 0 760 ${sorted.length * RH + 80}`} role="img" aria-label="Within-country spread of rent burden and purchase multiple for 22 countries">
              <text x="12" y="22" class="tick">Country</text><text x="196" y="22" text-anchor="end" class="tick">Cities</text><text x="748" y="22" text-anchor="end" class="tick">Rent / Buy</text>
              {#each spreadX.ticks(6) as t}<line x1={spreadX(t)} x2={spreadX(t)} y1="34" y2={sorted.length * RH + 44} class="gridline"/><text x={spreadX(t)} y={sorted.length * RH + 62} text-anchor="middle" class="tick">{t}×</text>{/each}
              {#each sorted as d (d.country)}
                {@const y = rowY(d.country) + RH / 2}
                {@const sel = d.country === selectedCountry}
                <!-- svelte-ignore a11y_click_events_have_key_events, a11y_no_noninteractive_element_interactions (keyboard users use the Country dropdown) -->
                <g class="row" class:sel role="graphics-symbol" style:transform={`translate(0px, ${y}px)`} onclick={() => selectedCountry = d.country}
                  onpointermove={e => showTip(e, d.country, [`${d.n} matched cities`, `Renting spread <b>${f2(d.rent_spread)}×</b>`, `Buying spread <b>${f2(d.buy_spread)}×</b>`])} onpointerleave={hideTip}>
                  <rect class="row-bg" x="0" y={-RH / 2} width="760" height={RH} rx="8" fill={sel ? C.hl : 'transparent'}/>
                  <text x="12" y="4.5" font-size="13.5" font-weight={sel ? 650 : 450}>{d.country}</text>
                  <text x="196" y="4.5" text-anchor="end" class="tick">{d.n}</text>
                  <line x1={spreadX(d.rent_spread)} x2={spreadX(d.buy_spread)} y1="0" y2="0" stroke={sel ? '#98a2b3' : '#d0d5dd'} stroke-width="2.5"/>
                  <circle cx={spreadX(d.rent_spread)} cy="0" r="6" fill={C.rent}/>
                  <rect x={spreadX(d.buy_spread) - 6} y="-6" width="12" height="12" rx="2" fill={C.buy}/>
                  <text x="748" y="4.5" text-anchor="end" class="tick">{f2(d.rent_spread)} / {f2(d.buy_spread)}</text>
                </g>
              {/each}
              <text x="455" y={sorted.length * RH + 78} text-anchor="middle" class="tick">Spread between cities (P90 ÷ P10)</text>
            </svg>
          </div>
          <div class="foot">
            <span class="small">Countries with ≥10 matched cities. With P75 ÷ P25 instead, the pattern holds in 19 of 22.</span>
            <details class="table"><summary>View as table</summary><div class="table-scroll"><table>
              <thead><tr><th>Country</th><th>Cities</th><th>Rent P90/P10</th><th>Buy P90/P10</th></tr></thead>
              <tbody>{#each sorted as d}<tr><th>{d.country}</th><td>{d.n}</td><td>{f2(d.rent_spread)}</td><td>{f2(d.buy_spread)}</td></tr>{/each}</tbody>
            </table></div></details>
          </div>
        </article>
      </div>
    </div>
  </section>

  <!-- 03: world map (innovative view) -->
  <section id="map">
    <div class="wrap">
      <div class="sec-head" use:reveal>
        <span class="eyebrow"><b>03</b> The map</span>
        <h2>Every city, one map.</h2>
        <p class="lead">Countries show the median of their cities. <strong>Click one</strong> to zoom in and see each city.</p>
      </div>
      <div class="map-full">
        <WorldMap {cities} bind:selectedCountry comparedIds={[first, second]} onCompare={compareFromMap} onPickCity={id => focusCity = id}/>
      </div>
      {#if mapCmp}
        <div class="cmp-slot" transition:pop>
          <ComparePanel {cities} bind:first bind:second recent={cmpSlot} nonce={cmpNonce} onOpen={() => go('comparison')} onClose={() => mapCmp = false}/>
        </div>
      {/if}
    </div>
  </section>

  <!-- 04: shortlist (one shared city drives three views) -->
  <section id="shortlist">
    <div class="wrap">
      <div class="sec-head" use:reveal>
        <span class="eyebrow"><b>04</b> Your shortlist</span>
        <h2>Stress-test a city.</h2>
        <p class="lead">Pick a city you're considering. All three views below update together.</p>
      </div>
      <form class="picker" onsubmit={e => { e.preventDefault(); pickFocus(); }}>
        <span class="lbl">Selected</span>
        <strong>{focusRec?.city}<span>, {focusRec?.country}</span></strong>
        <label for="focus-search" class="visually-hidden">Choose another city</label>
        <input id="focus-search" class="input" list="focus-cities" placeholder="Search 923 cities…" bind:value={cityQuery} onchange={pickFocus} autocomplete="off">
        <datalist id="focus-cities">{#each cities as d}<option value={`${d.city}, ${d.country}`}></option>{/each}</datalist>
        {#if focusRec?.purchase_multiple != null && focusRec?.rent_burden != null}
          <button type="button" class="btn" onclick={compareFocus} aria-expanded={listCmp}
            title={`Set ${focusRec.city} as city A and compare it with city B`}>Compare with city B</button>
        {/if}
      </form>
      {#if listCmp}
        <div class="cmp-slot" transition:pop>
          <ComparePanel {cities} bind:first bind:second recent={cmpSlot} nonce={cmpNonce} onOpen={() => go('comparison')} onClose={() => listCmp = false}/>
        </div>
      {/if}
      <RentRanking {cities} bind:focusId={focusCity}/>
      <RentPeers {cities} bind:focusId={focusCity}/>
      <CentreOutside {cities} bind:focusId={focusCity}/>
    </div>
  </section>

  <!-- 05: takeaway -->
  <section class="takeaway">
    <div class="wrap">
      <div class="sec-head" use:reveal>
        <span class="eyebrow"><b>05</b> The takeaway</span>
        <h2>A rent ranking answers<br>half the question.</h2>
      </div>
      <div class="qs" use:reveal={120}>
        <div><span class="r">Renting</span><p>How does rent compare with the income I expect?</p></div>
        <div><span class="b">Buying</span><p>How does a home's price compare with my annual income?</p></div>
      </div>
    </div>
  </section>

  <!-- Method notes and credits -->
  <section class="wrap methods" id="methods">
    <div use:reveal>
      <span class="eyebrow"><b>i</b> Method</span>
      <h2>One snapshot.<br>Clear assumptions.</h2>
      <div class="links">
        <a href={source} target="_blank" rel="noreferrer">Source dataset ↗</a>
        <a href={`${import.meta.env.BASE_URL}data/cities.csv`} download>Download cleaned data ↓</a>
      </div>
    </div>
    <div class="acc">
      <details open><summary>How the measures work</summary>
        <p><b>Rent burden</b> = centre one-bedroom rent ÷ average monthly net salary.<br><b>Purchase multiple</b> = 90 m² × centre price per m² ÷ annual net salary.</p>
        <p>Purchase multiples are not mortgage payments or years needed to save.</p></details>
      <details><summary>Which cities are included</summary>
        <p>{audit.raw_rows.toLocaleString()} source rows → {audit.quality_rows} with Numbeo's quality flag → {audit.rent_buy_complete} with complete rent, price and salary. Nothing is imputed. Extreme values are kept as published; some are likely reporting errors.</p></details>
      <details><summary>What's left out</summary>
        <p>This is a 2022 snapshot of crowd-sourced city averages. Taxes, financing, down payments, commuting and household differences are not modelled. The patterns describe variation, not causes.</p></details>
      <details><summary>Sources and credits</summary>
        <p>Housing and salary data: Numbeo 2022 via Kaggle (<a href={source} target="_blank" rel="noreferrer">copy</a>). Coordinates: <a href="https://www.geonames.org/" target="_blank" rel="noreferrer">GeoNames</a> (CC BY 4.0). Borders: <a href="https://www.naturalearthdata.com/" target="_blank" rel="noreferrer">Natural Earth</a>. Built with Svelte and D3.</p>
        <p>By Xuanang Ren, Yibo Sun and Harris Ahmed for CSC316, University of Toronto, Fall 2026. AI assistance is documented in the process book.</p></details>
    </div>
  </section>
  {/if}
</main>

<footer>
  <div class="wrap">
    <a href="#top" class="logo" aria-label="Back to top">
      <svg viewBox="0 0 32 32" aria-hidden="true"><rect width="32" height="32" rx="8" fill={C.ink}/><path d="M8 16l8-7 8 7v8H8z" fill={C.buy}/><rect x="14" y="18" width="4" height="6" fill={C.ink}/></svg>
      City / Home
    </a>
    <span class="credits">CSC316 Final Project · Xuanang Ren · Yibo Sun · Harris Ahmed</span>
    <nav aria-label="Footer">
      <a href={source} target="_blank" rel="noreferrer">Source ↗</a>
      <a href={`${import.meta.env.BASE_URL}data/cities.csv`} download>Data ↓</a>
      <a href="#top">Top ↑</a>
    </nav>
  </div>
</footer>
<Tip/>
