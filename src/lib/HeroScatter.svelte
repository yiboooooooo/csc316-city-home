<!--
  HeroScatter: every city with both measures, rent burden (x) vs purchase multiple (y),
  both on log scales. Values beyond the plotted range are pinned to the edge (hollow dots).
  Hover uses a Delaunay nearest-point search, so there is one listener for ~900 dots.
-->
<script>
  import { scaleLog, Delaunay, format } from 'd3';
  import { showTip, hideTip } from './tip.svelte.js';
  import { C } from './palette.js';

  let { cities = [], highlight = ['Japan|Tokyo', 'United States|Chicago'] } = $props();

  // Drawn at the container's real pixel width so labels stay legible on phones.
  let cw = $state(0);
  const W = $derived(Math.max(280, cw || 560)), H = $derived(Math.round(Math.min(410, Math.max(300, W * 0.72))));
  const L = 46, R = 14, T = 30, B = 42;
  const X = [10, 200], Y = [1, 100], BAND = [36, 44];
  const x = $derived(scaleLog().domain(X).range([L, W - R]).clamp(true));
  const y = $derived(scaleLog().domain(Y).range([H - B, T]).clamp(true));
  const XT = [10, 20, 40, 100, 200], YT = [1, 2, 5, 10, 20, 50, 100];
  const f1 = format('.1f');

  const pts = $derived(cities.filter(d => d.rent_burden != null && d.purchase_multiple != null).map(d => ({
    d, px: x(d.rent_burden), py: y(d.purchase_multiple),
    out: d.rent_burden < X[0] || d.rent_burden > X[1] || d.purchase_multiple < Y[0] || d.purchase_multiple > Y[1],
    band: d.rent_burden >= BAND[0] && d.rent_burden <= BAND[1]
  })));
  const nOut = $derived(pts.filter(p => p.out).length);
  const nBand = $derived(pts.filter(p => p.band).length);
  const delaunay = $derived(Delaunay.from(pts, p => p.px, p => p.py));
  const hl = $derived(highlight.map(id => pts.find(p => p.d.id === id)).filter(Boolean));
  const gap = $derived(hl.length === 2 ? Math.max(hl[0].d.purchase_multiple, hl[1].d.purchase_multiple) / Math.min(hl[0].d.purchase_multiple, hl[1].d.purchase_multiple) : null);
  const bx = $derived(hl.length === 2 ? Math.max(hl[0].px, hl[1].px) + 16 : 0);

  let svg, hover = $state(null);
  function move(e) {
    if (!pts.length || !svg) return;
    const m = svg.getScreenCTM();
    if (!m) return;
    const q = new DOMPoint(e.clientX, e.clientY).matrixTransform(m.inverse());
    const p = pts[delaunay.find(q.x, q.y)];
    if (!p || Math.hypot(p.px - q.x, p.py - q.y) > 22) return leave();
    hover = p;
    showTip(e, `${p.d.city}, ${p.d.country}`, [`Rent <b>${f1(p.d.rent_burden)}%</b> of monthly salary`, `Price <b>${f1(p.d.purchase_multiple)}×</b> annual salary`, ...(p.out ? ['Off the chart: pinned to the edge'] : [])]);
  }
  function leave() { hover = null; hideTip(); }
</script>

<figure class="hs" bind:clientWidth={cw}>
  <svg bind:this={svg} viewBox={`0 0 ${W} ${H}`} role="img"
    aria-label={`Scatterplot of ${pts.length} cities: rent burden against purchase multiple. ${hl.map(p => `${p.d.city}: rent ${f1(p.d.rent_burden)}%, price ${f1(p.d.purchase_multiple)}× salary`).join('; ')}.`}>
    <rect x={x(BAND[0])} y={T - 22} width={x(BAND[1]) - x(BAND[0])} height={H - B - T + 22} fill="#eef3ff" rx="4"/>
    <text x={x(BAND[1]) + 6} y={T - 9} class="band-l">Rent 36–44%{W >= 460 ? ' of salary' : ''}{#if nBand}{` · ${nBand}${W >= 460 ? ' cities' : ''}`}{/if}</text>

    {#each XT as t}<line x1={x(t)} x2={x(t)} y1={T} y2={H - B} class="g"/><text x={x(t)} y={H - B + 17} text-anchor="middle" class="tk">{t}%</text>{/each}
    {#each YT as t}<line x1={L} x2={W - R} y1={y(t)} y2={y(t)} class="g"/><text x={L - 8} y={y(t) + 4} text-anchor="end" class="tk">{t}×</text>{/each}
    <text x={W - R} y={H - 4} text-anchor="end" class="ax" fill={C.rent}>Rent ÷ monthly salary →</text>
    <text transform={`translate(10 ${T}) rotate(-90)`} text-anchor="end" class="ax" fill="#d9431a">Price of 90 m² ÷ annual salary →</text>

    <g class="dots">
      {#each pts as p (p.d.id)}
        <circle cx={p.px} cy={p.py} r={p.band ? 3 : 2.6} class="dot" class:band={p.band} class:out={p.out}
          style:animation-delay={`${Math.round((p.px - L) / (W - L - R) * 900 + (p.py % 7) * 20)}ms`}/>
      {/each}
    </g>

    {#if hl.length === 2}
      <g class="anno">
        <path d={`M${bx - 5},${hl[0].py} H${bx} V${hl[1].py} H${bx - 5}`} fill="none" stroke={C.buy} stroke-width="1.6"/>
        <text x={bx + 7} y={(hl[0].py + hl[1].py) / 2 - 2} class="gap">{f1(gap)}×</text>
        <text x={bx + 7} y={(hl[0].py + hl[1].py) / 2 + 13} class="gap-s">buying gap</text>
        {#each hl as p}
          <circle cx={p.px} cy={p.py} r="9" fill="none" stroke={C.ink} stroke-opacity=".18" stroke-width="5"/>
          <circle cx={p.px} cy={p.py} r="5" fill={C.ink} stroke="#fff" stroke-width="1.5"/>
          <text x={p.px - 13} y={p.py + 4.5} text-anchor="end" class="lab">{p.d.city} <tspan class="lab-v">{f1(p.d.purchase_multiple)}×</tspan></text>
        {/each}
      </g>
    {/if}

    {#if hover}
      <circle cx={hover.px} cy={hover.py} r="7" fill="none" stroke={C.ink} stroke-width="1.6" pointer-events="none"/>
    {/if}
    <rect x={L} y={T - 22} width={W - L - R} height={H - B - T + 22} fill="transparent" role="presentation"
      onpointermove={move} onpointerdown={move} onpointerleave={leave}/>
  </svg>
  <figcaption>
    <span><i class="sw"></i>Each dot is a city ({pts.length || '…'})</span>
    <span>Log scales{#if nOut}{` · ${nOut} extreme values pinned to edges`}{/if}</span>
  </figcaption>
</figure>

<style>
  .hs { margin: 0; }
  svg { display: block; width: 100%; height: auto; overflow: visible; touch-action: pan-y; }
  .g { stroke: #f0f2f5; }
  .tk { font-size: 11px; fill: #98a2b3; }
  .ax { font-size: 11.5px; font-weight: 600; }
  .band-l { font-size: 11px; font-weight: 600; fill: #2f6bff; }
  .dot { fill: #98a2b3; fill-opacity: .42; transform-box: fill-box; transform-origin: center;
    animation: pop .55s cubic-bezier(.2, .8, .2, 1.3) both; }
  .dot.band { fill: #475467; fill-opacity: .6; }
  .dot.out { fill: #fff; fill-opacity: 1; stroke: #98a2b3; stroke-width: 1; }
  @keyframes pop { from { opacity: 0; transform: scale(0); } to { opacity: 1; transform: scale(1); } }
  .anno { animation: fade .6s 1.1s both; pointer-events: none; }
  @keyframes fade { from { opacity: 0; transform: translateY(4px); } to { opacity: 1; transform: none; } }
  .lab { font-size: 13px; font-weight: 650; fill: #0b1220; paint-order: stroke; stroke: #fff; stroke-width: 4px; stroke-linejoin: round; }
  .lab-v { font-weight: 550; fill: #d9431a; }
  .gap { font-size: 17px; font-weight: 700; fill: #d9431a; letter-spacing: -0.02em; paint-order: stroke; stroke: #fff; stroke-width: 4px; }
  .gap-s { font-size: 11px; fill: #667085; paint-order: stroke; stroke: #fff; stroke-width: 4px; }
  figcaption { display: flex; justify-content: space-between; gap: 6px 16px; flex-wrap: wrap; margin-top: 10px; font-size: 12px; color: #98a2b3; }
  figcaption span { display: inline-flex; align-items: center; gap: 6px; }
  .sw { width: 7px; height: 7px; border-radius: 50%; background: #98a2b3; display: inline-block; }
  @media (prefers-reduced-motion: reduce) { .dot, .anno { animation: none; } }
</style>
