<!-- Animated number: counts up to `value` (instant with reduced motion). Screen readers get the final value. -->
<script>
  import { Tween } from 'svelte/motion';
  import { cubicOut } from 'svelte/easing';
  import { reducedMotion } from './reveal.js';

  let { value = 0, duration = 1400, fmt = v => Math.round(v).toLocaleString('en-US') } = $props();
  const t = new Tween(0, { easing: cubicOut });
  $effect(() => { t.set(value, { duration: reducedMotion() ? 0 : duration }); });
</script>

<span aria-hidden="true">{fmt(t.current)}</span><span class="visually-hidden">{fmt(value)}</span>
