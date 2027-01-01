// La progresion: dos graficas con la misma linea de tiempo, el objetivo y el desglose.
//
// El ritmo y la precision van cada uno en la suya y no con dos escalas en la misma:
// alli, donde se cruzan las lineas depende solo de como se elijan las escalas. Van
// juntas porque por separado enganan: subir a 70 ppm bajando al 85% es ir peor.
'use strict';

const CHARTS = [
  { id: 'ppm', unit: ' ppm', most: Infinity },
  { id: 'accuracy', unit: '%', most: 100 },
];
// Lo que proponen las casillas mientras no haya objetivo.
const SUGGESTED_GOAL = { ppm: 50, accuracy: 95 };
// Margenes de la grafica y alto, en rem.
const CHART = { height: 9, left: 2.9, right: 3.4, top: .8, bottom: 1.5 };

const filters = { mode: '', level: '', accents: null };
let progress = null;
let hovered = -1;

function svg(tag, attributes, text) {
  const element = document.createElementNS('http://www.w3.org/2000/svg', tag);
  for (const [name, value] of Object.entries(attributes)) element.setAttribute(name, value);
  if (text !== undefined) element.textContent = text;
  return element;
}

async function openProgress() {
  try {
    await loadProgress();
    fillGoal();
    show('progress-screen');
    drawCharts();
  } catch (error) { failed(error); }
}

async function loadProgress() {
  progress = await call('progress', filters.mode, filters.level, filters.accents);
  hovered = -1;
  paintTiles();
  paintGoalNote();
  paintGroups();
  paintKeys();
  paintBlocks();
  drawCharts();
}

function buildFilters() {
  const groups = [
    ['filter-mode', 'mode', { '': 'Todos', Frases: 'Frases', Contrarreloj: 'Contrarreloj' }],
    ['filter-level', 'level', { '': 'Todos', Facil: 'Fácil', Normal: 'Normal', Dificil: 'Difícil' }],
    ['filter-accents', 'accents', { null: 'Todas', false: 'Sin tildes', true: 'Con tildes' }],
  ];
  for (const [id, name, labels] of groups) {
    makeChoices(id, Object.keys(labels), (value) => labels[value], (value) => {
      filters[name] = name === 'accents' ? JSON.parse(value) : value;
      press(id, value);
      loadProgress().catch(failed);
    });
    press(id, filters[name]);
  }
}

// ---------------------------------------------------------------- Cifras

function paintTiles() {
  const { total, stats } = progress;
  const figure = (value) => (stats.games ? value.toFixed(1) : '–');
  const tiles = [
    [stats.games === total ? String(total) : `${stats.games} de ${total}`, 'Partidas'],
    [figure(stats.ppm_avg), 'Ppm de media'],
    [figure(stats.ppm_best), 'Mejor ppm'],
    [stats.games ? `${stats.accuracy_avg.toFixed(1)}%` : '–', 'Precisión media'],
  ];
  $('tiles').replaceChildren(...tiles.map(([value, label]) => make('div', { class: 'card' }, make('b', {}, value), label)));
}

function paintGroups() {
  const number = (value) => make('td', { class: 'number' }, String(value));
  $('groups').replaceChildren(...progress.groups.map((group) => make('tr', { class: group.label === 'Total' ? 'total' : '' },
    make('td', {}, group.label), make('td', {}, accentsText(group.accents)), number(group.games),
    number(group.ppm_avg.toFixed(1)), number(group.ppm_best.toFixed(1)),
    number(`${group.accuracy_avg.toFixed(1)}%`), number(group.errors_total))));
}

function makeMeter(name, part, figure, title) {
  const bar = make('b');
  bar.style.width = `${100 * part}%`;
  return [name, make('i', { title }, bar), make('span', { class: 'number' }, figure)];
}

function paintKeys() {
  const { games, min_presses: minimum, items } = progress.keys;
  const all = progress.stats.games;
  const played = games === all ? count(games, 'partida', 'partidas') : `${games} de ${count(all, 'partida', 'partidas')}`;
  $('keys-note').textContent = !games ? 'Ninguna partida del filtro guarda aún el recuento por tecla.'
    : items.length ? `De cada 100 veces que tocaba, cuántas fallaste. Con ${minimum} pulsaciones o más, en ${played}.`
      : `Ninguna tecla con fallos y ${minimum} pulsaciones o más, en ${played}.`;
  const worst = Math.max(...items.map((item) => item.rate), 1);
  $('weak-keys').replaceChildren(...items.flatMap(({ key, misses, presses, rate }) => (
    makeMeter(makeKeycap(key), rate / worst, `${rate.toFixed(1)}%`, `${misses} fallos en ${presses} pulsaciones`))));
}

function paintBlocks() {
  $('blocks').replaceChildren(...progress.blocks.flatMap(({ name, done, total }) => (
    makeMeter(make('span', {}, name), done / total, `${done}/${total}`, `${Math.round(100 * done / total)}%`))));
}

// ---------------------------------------------------------------- Objetivo

function fillGoal() {
  const { ppm, accuracy } = progress.goal ?? SUGGESTED_GOAL;
  $('goal-ppm').value = ppm;
  $('goal-accuracy').value = accuracy;
}

function paintGoalNote() {
  const { goal } = progress;
  $('goal-clear').hidden = !goal;
  if (!goal) $('goal-note').textContent = 'Aún no tienes. Elige un ritmo y una precisión para llegar a los dos en la misma partida.';
  else if (!goal.looked) {
    $('goal-note').textContent = progress.total ? 'No hay partidas con este filtro.' : 'Se empezará a contar con tu primera partida completa.';
  } else {
    const games = count(goal.looked, 'partida', 'partidas');
    $('goal-note').textContent = `Cumplido en ${goal.hits} de ${goal.looked === goal.window ? `las últimas ${games}` : games} del filtro.`;
  }
}

// Con coma o punto, y sin molestarse por un `%`. Lo que no sea un numero es `null`.
function readNumber(id) {
  const text = $(id).value.replace('%', '').replace(',', '.').trim();
  return text && Number.isFinite(Number(text)) ? Number(text) : null;
}

async function changeGoal(name, ...args) {
  try {
    const error = await call(name, ...args);
    if (error) { $('goal-note').textContent = error; return; }
    await loadProgress();
    fillGoal();
  } catch (error) { failed(error); }
}

$('goal-form').addEventListener('submit', (event) => {
  event.preventDefault();
  changeGoal('set_goal', readNumber('goal-ppm'), readNumber('goal-accuracy'));
});
$('goal-clear').addEventListener('click', () => changeGoal('clear_goal'));

// ---------------------------------------------------------------- Graficas

// Marcas redondas que abarcan los valores. Con todos iguales se abre un margen.
function roundTicks(values, most) {
  let low = Math.min(...values);
  let high = Math.max(...values);
  if (high - low < 1) { low -= 1; high += 1; }
  const rough = (high - low) / 3;
  const power = 10 ** Math.floor(Math.log10(rough));
  const step = [1, 2, 5, 10].map((times) => times * power).find((size) => size >= rough);
  const first = Math.max(0, Math.floor(low / step));
  const last = Math.min(Math.ceil(high / step), Math.round(most / step));
  return Array.from({ length: last - first + 1 }, (_, i) => Number(((first + i) * step).toFixed(6)));
}

function trendText({ trend }, unit) {
  if (trend === null) {
    const missing = progress.window * 2 - progress.stats.games;
    return `${missing === 1 ? 'Falta' : 'Faltan'} ${count(missing, 'partida', 'partidas')} para ver si mejoras`;
  }
  const change = Math.abs(trend).toFixed(1);
  const last = `Las ${progress.window} últimas`;
  if (change === '0.0') return `${last} van igual que las ${progress.window} anteriores`;
  return `${trend > 0 ? '▲' : '▼'} ${last} van ${change}${unit === '%' ? ' puntos' : unit} ${trend > 0 ? 'mejor' : 'peor'} que las ${progress.window} anteriores`;
}

function drawCharts() {
  if (!progress || $('charts').offsetParent === null) return;
  const games = progress.games.length;
  for (const element of $('charts').querySelectorAll('figure, .legend')) element.hidden = !games;
  $('charts-empty').hidden = games > 0;
  $('charts-empty').lastElementChild.textContent = progress.total
    ? 'No hay partidas completas con este filtro.'
    : 'Todavía no hay partidas completas. Juega unas cuantas y verás aquí cómo mejoras.';
  $('legend-goal').hidden = !progress.goal;
  $('legend-mean').textContent = `Media de las ${progress.window} últimas`;
  if (games) for (const chart of CHARTS) drawChart(chart);
  paintHover();
}

function drawChart(chart) {
  const rem = remSize();
  const root = $(`chart-${chart.id}`);
  const { values, smooth } = progress[chart.id];
  const goal = progress.goal?.[chart.id];
  const ticks = roundTicks(goal === undefined ? values : [...values, goal], chart.most);
  const width = root.parentElement.clientWidth;
  const [height, left, top] = [CHART.height * rem, CHART.left * rem, CHART.top * rem];
  const right = width - CHART.right * rem;
  const bottom = height - CHART.bottom * rem;
  const low = ticks[0];
  const high = ticks.at(-1);
  chart.x = (index) => (values.length === 1 ? (left + right) / 2 : left + index / (values.length - 1) * (right - left));
  chart.y = (value) => bottom - (value - low) / (high - low) * (bottom - top);
  Object.assign(chart, { top, bottom });

  root.setAttribute('viewBox', `0 0 ${width} ${height}`);
  root.style.height = `${height}px`;
  const parts = ticks.flatMap((tick) => [
    svg('line', { class: 'grid', x1: left, x2: right, y1: chart.y(tick), y2: chart.y(tick) }),
    svg('text', { class: 'tick', x: left - .5 * rem, y: chart.y(tick), 'text-anchor': 'end', 'dominant-baseline': 'middle' }, tick),
  ]);
  if (goal !== undefined) parts.push(svg('line', { class: 'target', x1: left, x2: right, y1: chart.y(goal), y2: chart.y(goal) }));
  const radius = (values.length > 60 ? .15 : .25) * rem;
  parts.push(...values.map((value, index) => svg('circle', { class: 'game', cx: chart.x(index), cy: chart.y(value), r: radius })));
  if (values.length > 1) {
    parts.push(svg('polyline', { class: 'mean', points: smooth.map((value, index) => `${chart.x(index)},${chart.y(value)}`).join(' ') }));
  }
  const last = smooth.length - 1;
  parts.push(
    svg('circle', { class: 'end', cx: chart.x(last), cy: chart.y(smooth[last]), r: .32 * rem }),
    svg('text', { class: 'last', x: chart.x(last) + .6 * rem, y: chart.y(smooth[last]), 'dominant-baseline': 'middle' }, smooth[last].toFixed(1)),
    svg('g', { class: 'cross' }),
  );
  const day = (index) => progress.games[index].date.split(' ')[0];
  parts.push(svg('text', { class: 'tick', x: left, y: height - .2 * rem }, day(0)));
  if (last > 0) parts.push(svg('text', { class: 'tick', x: right, y: height - .2 * rem, 'text-anchor': 'end' }, day(last)));
  root.replaceChildren(...parts);
  $(`trend-${chart.id}`).textContent = trendText(progress[chart.id], chart.unit);
}

// La misma partida en las dos graficas y un solo recuadro con todas sus cifras.
function paintHover() {
  const on = progress.games.length > 0 && hovered >= 0;
  $('tip').hidden = !on;
  for (const chart of CHARTS) {
    const cross = $(`chart-${chart.id}`).querySelector('.cross');
    if (!cross) continue;
    cross.replaceChildren();
    if (!on) continue;
    const x = chart.x(hovered);
    cross.append(
      svg('line', { x1: x, x2: x, y1: chart.top, y2: chart.bottom }),
      svg('circle', { cx: x, cy: chart.y(progress[chart.id].values[hovered]), r: .32 * remSize() }),
    );
  }
  if (!on) return;
  const { name, date } = progress.games[hovered];
  const row = (id, unit) => make('p', {}, make('b', {}, progress[id].values[hovered].toFixed(1) + unit), ` media ${progress[id].smooth[hovered].toFixed(1)}`);
  $('tip').replaceChildren(make('p', {}, name), make('p', { class: 'note' }, date), row('ppm', ' ppm'), row('accuracy', '%'));
  const box = $('charts').getBoundingClientRect();
  const plot = $('chart-ppm').getBoundingClientRect();
  const x = plot.left - box.left + CHARTS[0].x(hovered);
  const gap = remSize();
  const flip = x + gap + $('tip').offsetWidth > box.width;
  $('tip').style.left = `${flip ? x - gap - $('tip').offsetWidth : x + gap}px`;
}

function hover(index) {
  const games = progress?.games.length ?? 0;
  const next = games ? Math.max(-1, Math.min(games - 1, index)) : -1;
  if (next === hovered) return;
  hovered = next;
  paintHover();
}

$('charts').addEventListener('pointermove', (event) => {
  const games = progress?.games.length;
  if (!games) return;
  const at = event.clientX - $('chart-ppm').getBoundingClientRect().left;
  const first = CHARTS[0].x(0);
  const step = games > 1 ? (CHARTS[0].x(games - 1) - first) / (games - 1) : 1;
  hover(Math.max(0, Math.round((at - first) / step)));
});
$('charts').addEventListener('pointerleave', () => hover(-1));
$('charts').addEventListener('blur', () => hover(-1));
$('charts').addEventListener('keydown', (event) => {
  const step = { ArrowLeft: -1, ArrowRight: 1 }[event.key];
  if (!step || !progress?.games.length) return;
  event.preventDefault();
  hover(hovered < 0 ? progress.games.length - 1 : Math.max(0, hovered + step));
});
window.addEventListener('resize', drawCharts);
