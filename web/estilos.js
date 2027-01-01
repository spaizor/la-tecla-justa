// El estilo elegido. Va en la cabecera: la pagina se pinta ya con el suyo, que llega
// en la direccion (`index.html#papel`), y no se ve otro color mientras carga.
'use strict';

document.documentElement.dataset.style = location.hash.slice(1) || 'juguete';

const currentStyle = () => document.documentElement.dataset.style;

// Lo que cada estilo dibuja ademas de sus colores. `paint` lo monta al elegirlo o al
// cambiar el tamano de la ventana; `move` lo mueve con la partida.
const SCENES = {
  juguete: {},
  recreativa: { move: (...where) => moveRunners(...where) },
  papel: { paint: () => paintLandscape(), move: (...where) => moveWalker(...where) },
};

function paintScene() {
  $('backdrop').replaceChildren();
  SCENES[currentStyle()].paint?.();
  redrawMascots();
  if (game) moveGame();
  else restScene();
}

// `me` y `rival` van de 0 a 1. `rival` es `null` si no hay contra quien correr.
const moveScene = (me, rival, face) => SCENES[currentStyle()].move?.(me, rival, face);

// Fuera de la partida, el personaje espera a mitad de camino.
const restScene = () => moveScene(.3, null, 'happy');

function buildStyles(styles) {
  $('styles').replaceChildren(...styles.map(({ key, label }) => make('button', {
    // Con su propio `data-style`, cada boton sale ya con los colores de su estilo.
    'data-style': key, 'data-value': key, onclick: () => chooseStyle(key),
  }, label)));
  press('styles', currentStyle());
}

function chooseStyle(key) {
  document.documentElement.dataset.style = key;
  press('styles', key);
  paintScene();
  call('set_style', key).catch(failed);
}
