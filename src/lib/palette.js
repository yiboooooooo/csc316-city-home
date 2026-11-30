// Single source of truth for colours used inside SVG (CSS variables mirror these in style.css).
export const C = {
  ink: '#0b1220', muted: '#667085', faint: '#98a2b3', line: '#eaecf0', grid: '#f0f2f5', surface: '#f8fafc',
  rent: '#2f6bff', rentSoft: '#a9c1ff', buy: '#ff6a3d', buySoft: '#ffc4ad',
  hl: '#f2f6ff'
};
// Six-class sequential ramps for the map and legends (light → dark), matched to the measure colours.
export const RAMPS = {
  purchase_multiple: ['#fff3e8', '#ffd3b0', '#ffa574', '#ff6a3d', '#d9431a', '#7c2410'],
  rent_burden: ['#eef3ff', '#c9d8ff', '#93b1ff', '#5b87ff', '#2f5bdc', '#1d3480']
};
