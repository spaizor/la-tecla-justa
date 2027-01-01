// Lo que usan todas las pantallas: hablar con Python, los avisos y cambiar de una a otra.
'use strict';

const $ = (id) => document.getElementById(id);
const count = (amount, one, many) => `${amount} ${amount === 1 ? one : many}`;
const remSize = () => parseFloat(getComputedStyle(document.documentElement).fontSize);

let screen = '';

// Crea un elemento. Los hijos de texto entran como texto, nunca como HTML.
function make(tag, attributes = {}, ...children) {
  const element = document.createElement(tag);
  for (const [name, value] of Object.entries(attributes)) {
    if (name === 'class') element.className = value;
    else if (name.startsWith('on')) element.addEventListener(name.slice(2), value);
    else if (value !== undefined && value !== false) element.setAttribute(name, value);
  }
  element.append(...children);
  return element;
}

// ---------------------------------------------------------------- Python

// Las llamadas van en fila: cada una corre en su hilo, y «empezar» no puede
// adelantar a lo que se acaba de elegir.
let pendingCall = Promise.resolve();
function call(name, ...args) {
  const answer = pendingCall.then(() => window.pywebview.api[name](...args));
  pendingCall = answer.catch(() => {});
  return answer;
}

function reportError(error) {
  const text = error?.stack || String(error);
  try { window.pywebview.api.log_error(text); } catch { /* sin puente no hay donde apuntarlo */ }
}

// Para lo que pide una pantalla: si falla, se apunta y se avisa.
function failed(error) {
  reportError(error);
  alertBox('Algo ha fallado. El detalle está en info.log.');
}

window.addEventListener('error', (event) => reportError(event.error ?? event.message));
window.addEventListener('unhandledrejection', (event) => reportError(event.reason));

// ---------------------------------------------------------------- Avisos

// Los avisos hacen cola: al abrir puede haber dos ficheros estropeados.
const dialogs = [];
function openDialog(text, accept, cancel) {
  return new Promise((resolve) => {
    dialogs.push({ text, accept, cancel, resolve });
    if (!$('dialog').open) nextDialog();
  });
}
function nextDialog() {
  if (!dialogs.length) return;
  const { text, accept, cancel } = dialogs[0];
  $('dialog-text').textContent = text;
  $('dialog-accept').textContent = accept;
  $('dialog-cancel').hidden = !cancel;
  // Escape cierra sin elegir, y si no se quedaria lo del aviso anterior.
  $('dialog').returnValue = '';
  $('dialog').showModal();
  (cancel ? $('dialog-cancel') : $('dialog-accept')).focus();
}
$('dialog').addEventListener('close', () => {
  dialogs.shift().resolve($('dialog').returnValue === 'yes');
  nextDialog();
});

const alertBox = (text) => openDialog(text, 'Vale', false);
const askBox = (text, accept) => openDialog(text, accept, true);

// ---------------------------------------------------------------- Pantallas

function show(name) {
  screen = name;
  for (const section of document.querySelectorAll('.screen')) section.hidden = section.id !== name;
  document.activeElement?.blur();
  if (!game) restScene();
  // Lo que se desplaza se queda con el foco, para que valgan las flechas.
  const scroller = $(name).querySelector('.scroller');
  if (scroller) {
    scroller.scrollTop = 0;
    scroller.focus();
  }
}

// Marca cual de los botones de un grupo es el elegido.
function press(id, value) {
  for (const button of $(id).children) button.setAttribute('aria-pressed', button.dataset.value === String(value));
}

function makeChoices(id, values, label, pick) {
  $(id).replaceChildren(...values.map((value) => make('button', {
    'data-value': value,
    onclick: (event) => { event.stopPropagation(); pick(value); },
  }, label(value))));
}
