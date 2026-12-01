<!--
  RentPeers: among cities whose rent burden is close to the focus city's, how different are home prices?
  Rule (from docs/TEAM_HANDOFF.md): eligible = complete rent burden and purchase multiple (901 cities);
  exclude the focus city; keep cities within ±tolerance percentage points of its rent burden; sort by absolute
  difference, ties by id; show up to six.
  Context scatter: all eligible cities (x = rent burden, y = purchase multiple on a log scale), the ±tol band
  around the focus city, peers in orange. Hover uses a Delaunay nearest-point search; click re-centres.
  Off-scale values are pinned to the edge and counted, not dropped.
  Aligned rows keep each city's identity across two columns:
    left  = signed rent-burden difference from the focus city (narrow, centred on zero)
    right = purchase multiple on its own zero-based scale, with a reference line at the focus city.
  Hovering a row highlights its dot and vice versa. Props: cities, focusId (bindable).
-->
<script>
  import { scaleLinear, scaleLog, max, min, format, Delaunay } from 'd3';
  import { tick } from 'svelte';
  import { fade } from 'svelte/transition';
  import { showTip, hideTip } from './tip.svelte.js';
  import { C } from './palette.js';
  import { tweened, toSvg, spread, short, clamp, navStep, ms } from './ShortlistKit.svelte.js';
  import './views.css';
  let { cities = [], focusId = $bindable() } = $props();
  const uid = $props.id();

  const f1 = format('.1f'), f0 = format(',.0f');
  const MAXN = 6, TOL0 = 5, ROW_H = 44, W = 720;
  const L0 = 200, L1 = 330, R0 = 380, R1 = 650;   // row columns
  const SH = 300, ML = 46, MR = 18, MT = 28, MB = 38; // scatter frame
  const YMIN = 1, YMAX = 100;
  let tol = $state(TOL0);
  let hovered = $state(null);

  // ---- selection rule (unchanged) ----
  const eligible = $derived(cities.filter(d => d.rent_burden != null && d.purchase_multiple != null));
  const focus = $derived(eligible.find(d => d.id === focusId));
  const within = $derived(focus ? eligible.filter(d => d.id !== focus.id && Math.abs(d.rent_burden - focus.rent_burden) <= tol)
    .sort((a, b) => Math.abs(a.rent_burden - focus.rent_burden) - Math.abs(b.rent_burden - focus.rent_burden) || a.id.localeCompare(b.id)) : []);
  const peers = $derived(within.slice(0, MAXN));
  const rows = $derived(focus ? [focus, ...peers] : []);
  const peerSet = $derived(new Set(peers.map(d => d.id)));
  const withinSet = $derived(new Set(within.map(d => d.id)));
  const lo = $derived(min(rows, d => d.purchase_multiple)), hi = $derived(max(rows, d => d.purchase_multiple));

  // ---- scatter ----
  const xmaxT = $derived(focus ? Math.max(130, Math.ceil((focus.rent_burden + tol) / 10) * 10 + 10) : 130);
  // Two tweens: the x domain (rarely changes, moves all 901 dots) and the band/focus (moves 3 marks).
  const xm = tweened(() => xmaxT);
  const s = tweened(() => focus ? { b0: focus.rent_burden - tol, b1: focus.rent_burden + tol, fx: focus.rent_burden, fy: focus.purchase_multiple } : { b0: 0, b1: 0, fx: 0, fy: 10 });
  const sx = $derived(scaleLinear().domain([0, xm.current]).range([ML, W - MR]).clamp(true));
  const sxT = $derived(scaleLinear().domain([0, xmaxT]).range([ML, W - MR]).clamp(true));
  const sy = scaleLog().domain([YMIN, YMAX]).range([SH - MB, MT]).clamp(true);
  const off = $derived(eligible.filter(d => d.rent_burden > xmaxT || d.purchase_multiple > YMAX || d.purchase_multiple < YMIN).length);
  const delaunay = $derived(Delaunay.from(eligible, d => sxT(d.rent_burden), d => sy(d.purchase_multiple)));
  const hov = $derived(hovered ? eligible.find(d => d.id === hovered) : null);
  // Labels sit just beside the band (flipping left near the edge), spread so they never overlap.
  const labels = $derived(spread(rows.map(d => ({ d, y: sy(d.purchase_multiple) })), 15, MT + 6, SH - MB - 2));
  const labT = tweened(() => Object.fromEntries(labels.map(l => [l.d.id, l.ly])));
  const flip = $derived(focus ? sxT(focus.rent_burden + tol) > W - MR - 130 : false);
  const labX = $derived(flip ? sx(s.current.b0) - 10 : sx(s.current.b1) + 10);

  let ssvg = $state();
  function smove(e) {
    const [px, py] = toSvg(ssvg, e);
    const i = delaunay.find(px, py);
    const d = eligible[i];
    if (!d || Math.hypot(sxT(d.rent_burden) - px, sy(d.purchase_multiple) - py) > 18) { hovered = null; hideTip(); return; }
    hovered = d.id;
    tipFor(e, d);
  }
  function sclick() { if (hovered && hovered !== focusId) focusId = hovered; }
  function tipFor(e, d) {
    const sel = d.id === focus.id, diff = d.rent_burden - focus.rent_burden, rel = d.purchase_multiple / focus.purchase_multiple;
    showTip(e, `${d.city}, ${d.country}`, [
      `Rent <b>${f1(d.rent_burden)}%</b>${sel ? ' · reference' : ` · ${diff >= 0 ? '+' : '−'}${f1(Math.abs(diff))} pts`}`,
      `Buying <b>${f1(d.purchase_multiple)}×</b> salary${sel ? '' : ` · ${f1(rel)}× ${short(focus.city, 16)}`}`,
      ...(sel ? [] : [peerSet.has(d.id) ? 'Rent twin · click to re-centre' : 'Click to re-centre'])]);
  }

  // ---- aligned rows ----
  const dx = $derived(scaleLinear().domain([-tol, tol]).range([L0, L1]).clamp(true));
  const target = $derived({
    bmax: scaleLinear().domain([0, max(rows, d => d.purchase_multiple) || 10]).nice().domain()[1],
    r: Object.fromEntries(rows.map((d, i) => [d.id, { y: 46 + i * ROW_H, dx: dx(d.rent_burden - (focus?.rent_burden ?? 0)) }]))
  });
  const lay = tweened(() => target);
  const bx = $derived(scaleLinear().domain([0, lay.current.bmax]).range([R0, R1]));
  const bTicks = $derived(scaleLinear().domain([0, target.bmax]).ticks(5));
  const H = $derived(rows.length * ROW_H + 64);
  const L = id => lay.current.r[id] ?? target.r[id];
  let rowEls = {};
  let kb = $state(null);   // roving tab stop for the rows
  const tabId = $derived(rows.some(d => d.id === kb) ? kb : rows[Math.min(1, rows.length - 1)]?.id);
  function key(e, i) {
    const d = rows[i];
    if ((e.key === 'Enter' || e.key === ' ') && i > 0) { e.preventDefault(); focusId = d.id; return; }
    const step = navStep(e.key, MAXN);
    if (step == null) return;
    e.preventDefault();
    const n = rows[clamp(i + step, 0, rows.length - 1)];
    hovered = kb = n.id;
    rowEls[n.id]?.focus({ preventScroll: true });
  }
  async function pick(id) { focusId = kb = id; await tick(); rowEls[id]?.focus({ preventScroll: true }); }
</script>

<article class="vw" aria-labelledby="rp-title">
  <div class="vw-head">
    <div>
      <span class="vw-kicker buy">Rent twins</span>
      <h3 id="rp-title">Same rent burden. What does buying cost?</h3>
      <p>Cities within ±{tol} pts of {focus?.city ?? 'this city'} on rent, and their home prices.</p>
    </div>
    <div class="vw-controls">
      <label class="vw-range" for="rp-tol"><span>Rent within <b>±{tol} pts</b></span>
        <input id="rp-tol" type="range" min="1" max="10" step="1" bind:value={tol}>
      </label>
      {#if tol !== TOL0}<button class="link" onclick={() => tol = TOL0}>Reset</button>{/if}
    </div>
  </div>

  {#if !focus}
    <p class="vw-empty">No purchase price for this city. Pick another.</p>
  {:else}
  <div class="vw-grid">
    <div>
      <div class="vw-cap">
        <span><b>{f0(eligible.length)}</b> cities · <i class="vw-sw" style:background={C.buy}></i>{peers.length} closest · <i class="vw-sw" style:background={C.rent} style:opacity=".55"></i>{within.length - peers.length} more in band</span>
        <span class="vw-hint">Click a dot to re-centre</span>
      </div>
      <div class="vw-scroll">
        <svg bind:this={ssvg} viewBox={`0 0 ${W} ${SH}`} class="vw-scatter" role="img"
          aria-label={`Scatter of ${eligible.length} cities: rent burden against purchase multiple. ${focus.city} and ${within.length} cities within ±${tol} points are highlighted.`}>
          <defs><clipPath id={`${uid}-plot`}><rect x={ML - 8} y={MT - 8} width={W - MR - ML + 16} height={SH - MB - MT + 16}/></clipPath></defs>
          <text x={ML - 8} y="12" class="vw-axis">Price ÷ annual salary (×, log)</text>
          <text x={W - MR} y={SH - 6} text-anchor="end" class="vw-axis">Rent ÷ monthly salary (%)</text>
          {#each [1, 2, 5, 10, 20, 50, 100] as t}
            <line x1={ML} x2={W - MR} y1={sy(t)} y2={sy(t)} class="vw-grid-line"/>
            <text x={ML - 8} y={sy(t) + 3.5} text-anchor="end" class="vw-tick">{t}×</text>
          {/each}
          {#each sxT.ticks(6) as t (t)}
            <text x={sx(t)} y={SH - MB + 16} text-anchor="middle" class="vw-tick" transition:fade={{ duration: ms(200) }}>{t}%</text>
          {/each}
          <g clip-path={`url(#${uid}-plot)`}>
            <rect x={sx(s.current.b0)} width={Math.max(1, sx(s.current.b1) - sx(s.current.b0))} y={MT} height={SH - MB - MT} fill={C.rent} opacity=".08"/>
            <line x1={sx(s.current.b0)} x2={sx(s.current.b0)} y1={MT} y2={SH - MB} stroke={C.rent} stroke-opacity=".35" stroke-dasharray="2 3"/>
            <line x1={sx(s.current.b1)} x2={sx(s.current.b1)} y1={MT} y2={SH - MB} stroke={C.rent} stroke-opacity=".35" stroke-dasharray="2 3"/>
            <line x1={ML} x2={W - MR} y1={sy(s.current.fy)} y2={sy(s.current.fy)} stroke={C.ink} stroke-opacity=".35" stroke-dasharray="3 4"/>
            <g class="vw-cloud">
              {#each eligible as d (d.id)}
                {#if !withinSet.has(d.id) && d.id !== focus.id}<circle cx={sx(d.rent_burden)} cy={sy(d.purchase_multiple)} r="2.3"/>{/if}
              {/each}
            </g>
            {#each within as d (d.id)}
              {#if !peerSet.has(d.id)}<circle cx={sx(d.rent_burden)} cy={sy(d.purchase_multiple)} r="2.8" fill={C.rent} opacity=".55"/>{/if}
            {/each}
            {#each peers as d (d.id)}
              <circle cx={sx(d.rent_burden)} cy={sy(d.purchase_multiple)} r={hovered === d.id ? 6.5 : 5} fill={C.buy} stroke="#fff" stroke-width="1.5" in:fade={{ duration: ms(240) }}/>
            {/each}
            <circle cx={sx(s.current.fx)} cy={sy(s.current.fy)} r="6.5" fill={C.ink} stroke="#fff" stroke-width="2"/>
          </g>
          <text x={(sx(s.current.b0) + sx(s.current.b1)) / 2} y={MT - 6} text-anchor="middle" class="vw-tick" fill={C.rent}>±{tol}</text>
          {#each labels as l (l.d.id)}
            {@const sel = l.d.id === focus.id}
            {@const ly = labT.current[l.d.id] ?? l.ly}
            <g in:fade={{ duration: ms(240) }} class="vw-lab" class:on={hovered === l.d.id}>
              <path d={`M${sel ? sx(s.current.fx) : sx(l.d.rent_burden)},${sel ? sy(s.current.fy) : l.y} L${labX + (flip ? 4 : -4)},${ly}`} fill="none" stroke={sel ? C.ink : C.buy} stroke-opacity=".45"/>
              <text x={labX} y={ly + 4} text-anchor={flip ? 'end' : 'start'} class="vw-halo {sel ? 'vw-val' : 'vw-plab'}">{short(l.d.city, 14)} <tspan class="vw-mult">{f1(l.d.purchase_multiple)}×</tspan></text>
            </g>
          {/each}
          {#if hov}
            <circle cx={sx(hov.rent_burden)} cy={sy(hov.purchase_multiple)} r="9" fill="none" stroke={C.ink} stroke-width="1.5" pointer-events="none"/>
          {/if}
          {#if off}<text x={ML} y={SH - 6} class="vw-tick">{off} off-scale, pinned to edge</text>{/if}
          <!-- svelte-ignore a11y_click_events_have_key_events, a11y_no_static_element_interactions -->
          <rect x={ML - 10} y={MT - 10} width={W - MR - ML + 20} height={SH - MB - MT + 20} fill="transparent" style:cursor={hovered && hovered !== focusId ? 'pointer' : 'crosshair'}
            onpointermove={smove} onpointerleave={() => { hovered = null; hideTip(); }} onclick={sclick}/>
        </svg>
      </div>

      <div class="vw-scroll">
        <svg viewBox={`0 0 ${W} ${H}`} class="vw-list" role="group" aria-label={`${focus.city} and ${peers.length} rent twins`}
          onpointerleave={() => { hovered = null; hideTip(); }}>
          <text x={(L0 + L1) / 2} y="12" text-anchor="middle" class="vw-axis">Rent vs {short(focus.city, 14)} (pts)</text>
          <text x={(R0 + R1) / 2} y="12" text-anchor="middle" class="vw-axis">Price ÷ annual salary</text>
          {#each bTicks.filter(t => bx(t) <= R1 + 0.5) as tk (tk)}
            <g transition:fade={{ duration: ms(200) }}>
              <line x1={bx(tk)} x2={bx(tk)} y1="24" y2={H - 36} class="vw-grid-line"/><text x={bx(tk)} y={H - 18} text-anchor="middle" class="vw-tick">{tk}×</text>
            </g>
          {/each}
          {#each [-tol, 0, tol] as tk}<text x={dx(tk)} y={H - 18} text-anchor="middle" class="vw-tick">{tk > 0 ? '+' : ''}{tk}</text>{/each}
          <line x1={dx(0)} x2={dx(0)} y1="24" y2={H - 36} stroke={C.line} stroke-width="1.5"/>
          <line x1={bx(focus.purchase_multiple)} x2={bx(focus.purchase_multiple)} y1="24" y2={H - 36} stroke={C.ink} stroke-dasharray="3 4" opacity=".5"/>
          <g role="listbox" aria-label="Reference city and rent twins" tabindex="-1">
            {#each rows as d, i (d.id)}
              {@const p = L(d.id)}
              {@const y = p.y}
              {@const sel = i === 0}
              {@const bw = Math.max(2, Math.min(bx(d.purchase_multiple), R1 + 30) - R0)}
              <g class="vw-row" class:sel class:dim={hovered && hovered !== d.id && !sel} role="option" aria-selected={sel} tabindex={d.id === tabId ? 0 : -1}
                bind:this={rowEls[d.id]} in:fade={{ duration: ms(240) }}
                aria-label={sel ? `${d.city}, reference: rent ${f1(d.rent_burden)}%, buying ${f1(d.purchase_multiple)}×` : `${d.city}, ${d.country}: rent ${f1(d.rent_burden)}%, buying ${f1(d.purchase_multiple)}×`}
                onclick={() => { if (!sel) pick(d.id); }} onkeydown={e => key(e, i)} onfocus={() => hovered = d.id} onblur={() => hovered = null}
                onpointermove={e => { hovered = d.id; tipFor(e, d); }}>
                <rect class="vw-hl" x="0" y={y - ROW_H / 2 + 2} width={W} height={ROW_H - 4} rx="10" class:hot={hovered === d.id}/>
                <text x="12" y={y - 2} class="vw-name">{short(d.city, 20)}</text>
                <text x="12" y={y + 14} class="vw-sub">{short(d.country, 15)} · {f1(d.rent_burden)}%</text>
                <circle cx={p.dx} cy={y} r={sel ? 6.5 : 5.5} fill={sel ? C.ink : C.rent}/>
                <rect x={R0} y={y - 10} width={bw} height="20" rx="5" fill={sel ? C.ink : C.buy} class="vw-barh"/>
                <text x={R0 + bw + 8} y={y + 4.5} class="vw-val">{f1(d.purchase_multiple)}×</text>
              </g>
            {/each}
          </g>
        </svg>
      </div>
      <p class="vw-note">{within.length} {within.length === 1 ? 'city' : 'cities'} within ±{tol} pts{within.length > MAXN ? `; ${MAXN} closest shown` : ''}. Extreme values kept as published.</p>
    </div>

    <aside class="vw-aside" aria-live="polite">
      {#if peers.length}
        <span class="vw-over">Price gap, rent twins</span>
        <div class="big">{f1(hi / lo)}<small>×</small></div>
        <p>Buying spans <strong>{f1(lo)}×</strong> to <strong>{f1(hi)}×</strong> salary at near-identical rent.</p>
        <div class="vw-spark" aria-hidden="true">
          {#each rows as d (d.id)}
            {@const t = (Math.log(d.purchase_multiple) - Math.log(lo)) / (Math.log(hi) - Math.log(lo) || 1)}
            <i style:left={`${clamp(t, 0, 1) * 100}%`} style:background={d.id === focus.id ? C.ink : C.buy} class:big={d.id === focus.id}></i>
          {/each}
        </div>
      {:else}
        <span class="vw-over">No rent twins</span>
        <p>Nothing within ±{tol} pts.</p>
        {#if tol < 10}<button class="link" onclick={() => tol = Math.min(10, tol + 3)}>Widen to ±{Math.min(10, tol + 3)}</button>{/if}
      {/if}
      <p class="vw-note">Purchase multiples aren't years of saving.</p>
    </aside>
  </div>
  {/if}
</article>
