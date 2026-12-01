// Motion helpers shared by the page shell.
export const reducedMotion = () =>
  typeof window !== 'undefined' && !!window.matchMedia?.('(prefers-reduced-motion: reduce)').matches;

// use:reveal: marks a block for the CSS scroll-driven fade-in (see .reveal in style.css).
// Content is never hidden by JS; browsers without scroll-driven animations simply show it.
export function reveal(node, delay = 0) {
  node.classList.add('reveal');
  if (delay) node.style.animationDelay = `${delay}ms`;
}
