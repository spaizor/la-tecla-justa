// El README dentro del juego. Los bloques llegan ya interpretados desde Python.
'use strict';

// Los titulos de nivel 4 en adelante se pintan como los de nivel 3.
const README_LEVELS = 3;

async function openReadme() {
  try {
    if (!$('readme-text').childElementCount) {
      $('readme-text').replaceChildren(...(await call('readme')).map(makeBlock));
    }
    show('readme');
  } catch (error) { failed(error); }
}

function makeBlock(block) {
  if (block.type === 'heading') {
    return make(`h${Math.min(block.level, README_LEVELS) + 1}`, { 'data-anchor': block.anchor }, block.text);
  }
  if (block.type === 'code') return make('pre', {}, block.text);
  if (block.type === 'table') {
    return make('table', {}, ...block.rows.map((row, index) => (
      make('tr', {}, ...row.map((cell) => make(index ? 'td' : 'th', {}, ...cell.map(makeSpan)))))));
  }
  if (block.marker) {
    return make('p', { class: 'item' }, make('span', { class: 'marker' }, block.marker), make('span', {}, ...block.spans.map(makeSpan)));
  }
  return make('p', {}, ...block.spans.map(makeSpan));
}

function makeSpan({ text, style, link }) {
  const tags = { bold: 'b', italic: 'em', code: 'code' };
  const content = style ? make(tags[style], {}, text) : text;
  if (!link) return content;
  // Sin `href`: la ventana es el juego y no puede irse a otra pagina.
  const follow = () => followLink(link);
  return make('a', {
    tabindex: 0, role: 'link', onclick: follow,
    onkeydown: (event) => { if (event.key === 'Enter') follow(); },
  }, content);
}

async function followLink(link) {
  if (link.startsWith('#')) {
    $('readme-text').querySelector(`[data-anchor="${CSS.escape(link.slice(1))}"]`)?.scrollIntoView();
    return;
  }
  try {
    const error = await call('open_link', link);
    if (error) alertBox(error);
  } catch (error) { failed(error); }
}
