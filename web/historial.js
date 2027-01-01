// El historial: todas las partidas guardadas, y borrar una.
'use strict';

async function openHistory() {
  try {
    paintHistory(await call('history'));
    show('history');
  } catch (error) { failed(error); }
}

function paintHistory({ games, best, limit }) {
  const saved = `${count(games.length, 'partida guardada', 'partidas guardadas')}. Se conservan las ${limit} últimas y tus récords.`;
  $('history-note').textContent = best
    ? `Tu mejor ritmo: ${best.ppm.toFixed(1)} ppm en ${best.name}, el ${best.date}. ${saved}`
    : games.length ? `Todavía no hay ninguna partida completa. ${saved}` : '';
  $('history-table').hidden = !games.length;
  $('history-empty').hidden = games.length > 0;
  $('history-rows').replaceChildren(...games.map(makeGameRow));
}

function makeGameRow(game, index) {
  const number = (value) => make('td', { class: 'number' }, String(value ?? '–'));
  const status = !game.completed ? 'Incompleta' : game.goal ? '★ Objetivo' : '';
  return make('tr', { class: !game.completed ? 'cut' : game.goal ? 'met' : '' },
    make('td', { class: 'date' }, game.date),
    make('td', {}, game.name, game.length ? make('small', {}, ` ${game.length}`) : ''),
    make('td', {}, accentsText(game.accents)),
    number(game.ppm.toFixed(1)),
    number(`${game.accuracy.toFixed(1)}%`),
    number(game.errors),
    number(game.phrases),
    number(game.time),
    make('td', { class: 'status', title: game.completed ? undefined : 'Se cortó antes de acabar: no cuenta para récords ni medias' }, status),
    make('td', {}, make('button', {
      class: 'remove', title: 'Borrar esta partida', 'aria-label': `Borrar la partida del ${game.date}`,
      onclick: () => deleteGame(game, index),
    }, '✕')),
  );
}

const accentsText = (accents) => ({ true: 'Sí', false: 'No' })[accents] ?? '';

async function deleteGame(game, index) {
  const sure = await askBox(`¿Borrar la partida del ${game.date}?\n\n${game.name}, ${game.ppm.toFixed(1)} ppm. No se puede deshacer.`, 'Borrar');
  if (!sure) return;
  try {
    const { error, history } = await call('delete_game', index, game.date);
    paintHistory(history);
    if (error) alertBox(error);
  } catch (error) { failed(error); }
}
