// Motion helpers shared by the page shell.
export const reducedMotion = () =>
  typeof window !== 'undefined' && !!window.matchMedia?.('(prefers-reduced-motion: reduce)').matches;

// use:reveal: fade/slide an element in the first time it scrolls into view.
// Fail-safe: besides IntersectionObserver it checks position on scroll/resize and shortly after mount,
// and forces content visible after a few seconds, so a missed observer callback (background tab,
// headless capture, jump links) can never leave content hidden. No-op with reduced motion.
export function reveal(node, delay = 0) {
  if (typeof window === 'undefined' || reducedMotion()) return;
  node.classList.add('reveal');
  if (delay) node.style.transitionDelay = `${delay}ms`;
  let done = false;
  const show = () => {
    if (done) return;
    done = true;
    node.classList.add('in');
    cleanup();
  };
  const check = () => { if (node.getBoundingClientRect().top < window.innerHeight * 0.95) show(); };
  const io = typeof IntersectionObserver !== 'undefined'
    ? new IntersectionObserver(([e]) => { if (e.isIntersecting) show(); }, { threshold: 0.01 })
    : null;
  io?.observe(node);
  window.addEventListener('scroll', check, { passive: true });
  window.addEventListener('resize', check);
  const t1 = setTimeout(check, 60);
  const t2 = setTimeout(show, 4000);
  function cleanup() {
    io?.disconnect();
    window.removeEventListener('scroll', check);
    window.removeEventListener('resize', check);
    clearTimeout(t1); clearTimeout(t2);
  }
  return { destroy: cleanup };
}
