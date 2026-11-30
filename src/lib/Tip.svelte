<script>
  import { tip, hideTip } from './tip.svelte.js';
</script>

<svelte:window onscroll={hideTip}/>

{#if tip.on}
  <div class="tip" role="tooltip" style:left={`${tip.x}px`} style:top={`${tip.y}px`}>
    <strong>{tip.title}</strong>
    {#each tip.lines as l}<span>{@html l}</span>{/each}
  </div>
{/if}

<style>
  .tip { position: fixed; z-index: 100; pointer-events: none; max-width: 260px; padding: 10px 12px; border-radius: 10px;
    background: rgba(11, 18, 32, .94); color: #fff; font-size: 12.5px; line-height: 1.5; backdrop-filter: blur(6px);
    box-shadow: 0 12px 32px -8px rgba(11, 18, 32, .35); font-variant-numeric: tabular-nums; }
  strong { display: block; font-weight: 600; margin-bottom: 2px; }
  span { display: block; color: #c6cbd6; }
  span :global(b) { color: #fff; font-weight: 600; }
</style>
