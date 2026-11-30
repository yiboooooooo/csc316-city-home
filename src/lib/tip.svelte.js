// Shared tooltip state. Any view calls showTip(event, title, lines) / hideTip(); <Tip/> renders it once.
export const tip = $state({ on: false, x: 0, y: 0, title: '', lines: [] });
export function showTip(e, title, lines = []) {
  const w = 260, h = 40 + lines.length * 20;
  tip.x = Math.min(e.clientX + 14, window.innerWidth - w - 8);
  tip.y = e.clientY + 16 + h > window.innerHeight ? e.clientY - h - 10 : e.clientY + 16;
  tip.title = title; tip.lines = lines; tip.on = true;
}
export function hideTip() { tip.on = false; }
