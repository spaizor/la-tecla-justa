// El teclado espanol dibujado: que teclas hacen falta para cada caracter y sus luces.
'use strict';

const KEY_ROWS = ["º1234567890'¡", ' qwertyuiop`+', '  asdfghjklñ´ç', '⇧<zxcvbnm,.-⇧'];
const WITH_SHIFT = {
  'ª': 'º', '!': '1', '"': '2', '·': '3', '$': '4', '%': '5', '&': '6', '/': '7', '(': '8', ')': '9', '=': '0',
  '?': "'", '¿': '¡', '*': '+', ';': ',', ':': '.', '_': '-', '>': '<',
};
const WITH_ALTGR = { '\\': 'º', '|': '1', '@': '2', '#': '3', '€': 'e', '[': '`', ']': '+', '{': '´', '}': 'ç' };
const DIAERESIS = '\u0308';

const keyElements = {};

function buildKeyboard(container) {
  const addKey = (row, name, label, grow) => {
    const key = make('kbd', {}, label);
    if (grow) key.style.flexGrow = grow;
    (keyElements[name] ??= []).push(key);
    row.append(key);
  };
  const addGap = (row, grow) => {
    const gap = document.createElement('span');
    gap.style.flexGrow = grow;
    row.append(gap);
  };
  for (const names of KEY_ROWS) {
    const row = document.createElement('div');
    for (const name of names) {
      if (name === ' ') addGap(row, .45);
      else addKey(row, name, name, name === '⇧' ? 1.7 : 0);
    }
    container.append(row);
  }
  const bottom = document.createElement('div');
  addGap(bottom, 2);
  addKey(bottom, ' ', '', 5);
  addKey(bottom, 'altgr', 'Alt Gr', 1.2);
  addGap(bottom, 1.2);
  container.append(bottom);
}

// Las teclas que escriben un caracter. Una tilde son dos: la muerta y la letra.
function keysFor(char) {
  if (WITH_SHIFT[char]) return ['⇧', WITH_SHIFT[char]];
  if (WITH_ALTGR[char]) return ['altgr', WITH_ALTGR[char]];
  const lower = char.toLowerCase();
  const shift = lower === char ? [] : ['⇧'];
  const parts = lower === 'ñ' || lower === 'ç' ? [lower] : [...lower.normalize('NFD')];
  if (parts.length > 1) return [...(parts[1] === DIAERESIS ? ['⇧'] : []), '´', ...shift, parts[0]];
  return [...shift, lower];
}

function lightKeys(char, className, milliseconds) {
  for (const name of keysFor(char)) {
    for (const key of keyElements[name] ?? []) {
      key.classList.add(className);
      if (milliseconds) setTimeout(() => key.classList.remove(className), milliseconds);
    }
  }
}

function pointNextKey(char) {
  for (const keys of Object.values(keyElements)) for (const key of keys) key.classList.remove('next');
  if (char) lightKeys(char, 'next');
}

// Una tecla suelta con su nombre: el espacio no se ve escrito tal cual.
function makeKeycap(key) {
  return key === ' ' ? make('kbd', { class: 'wide' }, 'espacio') : make('kbd', {}, key);
}
