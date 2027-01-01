// La mascota: una tecla con la virgulilla de la ene por flequillo.
'use strict';

const MASCOT_FACES = {
  happy: '<ellipse cx="45" cy="54" rx="7" ry="9"/><ellipse cx="75" cy="54" rx="7" ry="9"/><path d="M47 51a3 3 0 1 0-4-2M77 51a3 3 0 1 0-4-2" fill="#fff"/><path d="M48 70q12 12 24 0" class="line"/>',
  cheer: '<path d="M37 56q8-12 16 0M67 56q8-12 16 0" class="line"/><path d="M46 67h28q-3 17-14 17T46 67z"/><path d="M53 79q7-6 14 0-7 7-14 0z" fill="#ff8f8f"/>',
  oops: '<path d="M38 48l13 11M51 48L38 59M69 48l13 11M82 48L69 59" class="line"/><ellipse cx="60" cy="76" rx="7" ry="8"/>',
};

// La de pixeles. Cada letra es un color, y las caras solo cambian alguna fila.
const PIXEL_COLORS = { o: '#15051b', w: '#fff0d9', e: '#ff6b94', t: '#ff6b94', k: '#15051b' };
const PIXEL_ROWS = [
  '..oooooooooo..', '.owwwwwwwwwwo.', 'owwwttwwwtwwwo', 'owtwwtttwwwwwo', 'owwwwwwwwwwwwo', 'owwkkwwwwkkwwo', 'owwkkwwwwkkwwo',
  'owwwwwwwwwwwwo', 'owwwkwwwwkwwwo', 'owwwwkkkkwwwwo', 'oeeeeeeeeeeeeo', '.oeeeeeeeeeeo.', '..oooooooooo..', '...tt....tt...',
];
const PIXEL_FACES = {
  happy: {},
  cheer: { 5: 'owwwkwwwwkwwwo', 6: 'owwkwkwwkwkwwo', 8: 'owwwkkkkkkwwwo' },
  oops: { 5: 'owkwkwwwkwkwwo', 6: 'owwkwwwwwkwwwo', 8: 'owwwwkkkkwwwwo', 9: 'owwwkwwwwkwwwo' },
};

function drawVectorMascot(face) {
  return `<svg viewBox="0 0 120 126" role="img" aria-label="Mascota: una tecla con cara">
    <style>.line{fill:none;stroke:var(--ink);stroke-width:5;stroke-linecap:round;stroke-linejoin:round}</style>
    <ellipse cx="60" cy="120" rx="44" ry="5" fill="#0002"/>
    <g fill="var(--main)"><rect x="32" y="104" width="18" height="15" rx="7"/><rect x="70" y="104" width="18" height="15" rx="7"/></g>
    <rect x="8" y="22" width="104" height="90" rx="24" fill="var(--mascot-edge)"/><rect x="8" y="10" width="104" height="88" rx="24" fill="var(--card)" stroke="var(--mascot-edge)" stroke-width="2"/>
    <path d="M38 33q9-13 21-4t22-5" fill="none" stroke="var(--main)" stroke-width="8" stroke-linecap="round"/>
    <g fill="var(--ink)">${MASCOT_FACES[face]}</g></svg>`;
}

function drawPixelMascot(face) {
  const rows = PIXEL_ROWS.map((row, y) => PIXEL_FACES[face][y] ?? row);
  // Un pelo mas grandes que su hueco, para que no se vean rayas entre pixeles.
  const dots = rows.flatMap((row, y) => [...row].map((pixel, x) => (
    pixel === '.' ? '' : `<path d="M${x} ${y}h1.1v1.1h-1.1z" fill="${PIXEL_COLORS[pixel]}"/>`)));
  return `<svg viewBox="0 0 14 14" shape-rendering="crispEdges" role="img" aria-label="Mascota: una tecla con cara">${dots.join('')}</svg>`;
}

const drawMascot = (face) => (currentStyle() === 'recreativa' ? drawPixelMascot(face) : drawVectorMascot(face));

// Cada hueco recuerda su cara para no volver a dibujarla con cada tecla.
function setMascot(element, face) {
  if (element.dataset.face === face) return;
  element.dataset.face = face;
  element.innerHTML = drawMascot(face);
}

function redrawMascots() {
  for (const element of document.querySelectorAll('[data-face]')) element.innerHTML = drawMascot(element.dataset.face);
}
