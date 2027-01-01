// El paisaje del cuento de papel. El camino es la misma curva que recorre el personaje.
//
// Se dibuja a la medida de la ventana: las colinas y el camino se estiran a lo ancho,
// y los arboles, las nubes y el sol solo se recolocan, para que no salgan deformados.
'use strict';

const LAND = { width: 1240, height: 690 };
const PATH = 'M-20 612C120 560 210 640 350 596S560 520 690 566 900 628 1010 560 1150 500 1180 506';
const WALKER = { width: 86, height: 92 };

function paintLandscape() {
  const width = LAND.height * innerWidth / innerHeight;
  const stretch = width / LAND.width;
  const wide = (path) => path.replace(/(-?[\d.]+) (-?[\d.]+)/g, (_, x, y) => `${(x * stretch).toFixed(1)} ${y}`);
  const at = (x) => `transform="translate(${((stretch - 1) * x).toFixed(1)})"`;
  const flower = (x, y, radius) => `<circle cx="${x * stretch}" cy="${y}" r="${radius}"/>`;
  $('backdrop').innerHTML = `<svg viewBox="0 0 ${width} ${LAND.height}" preserveAspectRatio="none">
    <defs><linearGradient id="sky" x2="0" y2="1"><stop stop-color="#6cc4e6"/><stop offset="1" stop-color="#d3f0ee"/></linearGradient></defs>
    <rect width="${width}" height="${LAND.height}" fill="url(#sky)"/>
    <g ${at(1030)}><circle cx="1030" cy="150" r="74" fill="#ffb45c"/><circle cx="1030" cy="150" r="58" fill="#ffd07a"/></g>
    <g fill="#fffdf6"><path ${at(460)} d="M400 236q6-32 40-28 18-30 52-12 32-10 38 20 26 2 24 20z" opacity=".85"/><path ${at(700)} d="M640 110q6-28 36-26 18-26 46-10 30-8 34 20 24 2 22 16z" opacity=".7"/></g>
    <path d="${wide('M0 470Q150 350 330 440T640 400 940 430 1240 360L1240 690 0 690z')}" fill="#9fd8cc"/>
    <path d="${wide('M0 520Q190 420 400 500T800 470 1240 450L1240 690 0 690z')}" fill="#63b8a8"/>
    <g ${at(60)}><path d="M16 536l34-96 34 96zM74 540l24-70 24 70z" fill="#2f8677"/><path d="M50 440l34 96h-34z" fill="#206b60"/></g>
    <g ${at(930)}><path d="M880 500l34-100 34 100zM945 505l26-74 26 74z" fill="#2f8677"/><path d="M914 400l34 100h-34zM971 431l26 74h-26z" fill="#206b60"/></g>
    <path d="${wide('M0 590C120 530 210 610 350 566S560 490 690 536 900 598 1010 530 1150 470 1240 486L1240 690 0 690z')}" fill="#2f9a86"/>
    <path id="path" d="${wide(PATH)}" fill="none" stroke="#ffe3a8" stroke-width="17" stroke-linecap="round"/>
    <path d="${wide('M0 660Q200 616 430 662T860 650 1240 622L1240 690 0 690z')}" fill="#17635f"/>
    <g fill="#ffb45c">${flower(90, 664, 7)}${flower(480, 676, 7)}${flower(790, 672, 7)}</g>
    <g fill="#fffdf6">${flower(260, 660, 6)}${flower(620, 676, 6)}${flower(1090, 656, 6)}</g>
    <g ${at(1176)}><path d="M1176 508V408" stroke="#0f3440" stroke-width="7" stroke-linecap="round"/><path d="M1174 410l-62 20 62 22z" fill="#c93c1c"/></g>
    <g id="walker"></g></svg>`;
}

function moveWalker(me, _rival, face) {
  const walker = $('walker');
  // En las demas pantallas quedaria a medias detras de las tarjetas.
  walker.style.display = screen === 'home' || screen === 'play' ? '' : 'none';
  if (walker.dataset.walking !== face) {
    walker.innerHTML = `<svg width="${WALKER.width}" height="${WALKER.height}"></svg>`;
    walker.firstChild.innerHTML = drawMascot(face);
    walker.dataset.walking = face;
  }
  const path = $('path');
  const point = path.getPointAtLength(path.getTotalLength() * (.07 + .86 * me));
  walker.setAttribute('transform', `translate(${point.x - WALKER.width / 2} ${point.y - WALKER.height + 4})`);
}
