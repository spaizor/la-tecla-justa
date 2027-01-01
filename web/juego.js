// El inicio, la partida y el resultado.
//
// La regla que manda: la tecla equivocada no escribe. Se apunta como error y el
// cursor no avanza, asi que lo escrito es siempre un trozo correcto de la frase.
//
// Aqui se lleva lo que tiene que verse al momento. Lo que se guarda lo calcula
// Python: cada frase se le manda con todas las teclas pulsadas y las repasa.
'use strict';

const COUNTDOWN_STEPS = ['3', '2', '1'];
const COUNTDOWN_MS = 700;
const GO_MS = 400;
const WARN_SECONDS = 10;
const DANGER_SECONDS = 5;
// Con el crono recien arrancado el ppm se dispara a miles.
const MIN_PPM_SECONDS = 1;
const FLASH_MS = 240;
const HIT_MS = 130;
const TICK_MS = 100;
const STREAK_CHEER = 25;
// Lo que se ven el sello y el «+1» al completar una frase.
const STAMP_MS = 1300;
// Ritmo con el que se mide el avance en contrarreloj si no hay record ni objetivo.
const LONE_PPM = 50;
// Lo que tarda el resultado en aceptar teclas: quien teclea deprisa sigue
// pulsando cuando se acaba el tiempo, y empezaria otra partida sin querer.
const RESULT_LOCK_MS = 900;
const SKIP_HINT = 'Tab salta la frase';
const FOCUS_NOTICE = 'Las teclas no llegan al juego: haz clic en la frase para seguir.';
const CAPS_NOTICE = 'Bloq Mayús está activado.';
const PASTE_NOTICE = 'Aquí no se puede pegar: hay que escribirla.';

const calm = matchMedia('(prefers-reduced-motion: reduce)');

let choice = {};
let game = null;
let capsLock = false;
let resultShownAt = 0;

function fail(error) {
  reportError(error);
  game = null;
  show('home');
  alertBox('Algo ha fallado y la partida se ha parado. El detalle está en info.log.');
}

function setFigure(id, value, unit) {
  $(id).replaceChildren(`${value} `, make('small', {}, unit));
}

// ---------------------------------------------------------------- Inicio

function paintChoice() {
  const timed = choice.modo === 'Contrarreloj';
  for (const card of document.querySelectorAll('.mode')) {
    const on = card.dataset.mode === choice.modo;
    card.classList.toggle('on', on);
    card.querySelector('button').setAttribute('aria-pressed', on);
  }
  press('counts', timed ? '' : choice.frases);
  press('durations', timed ? choice.duracion : '');
  press('levels', choice.nivel);
  $('accents').checked = choice.tildes;
  $('pending').checked = choice.pendientes;
  press('tolerances', choice.fallos);
  // Sin «solo pendientes» no se completa nada: el margen no pinta nada.
  for (const button of $('tolerances').children) button.disabled = !choice.pendientes;
}

function choose(changes) {
  choice = { ...choice, ...changes };
  paintChoice();
  const asked = choice;
  call('choose', choice).then((overview) => { if (asked === choice) paintFacts(overview); }).catch(reportError);
}

function paintFacts({ best, goal, done }) {
  const fact = (before, value, after) => make('span', {}, before, make('b', {}, String(value)), after);
  const facts = [best === null ? 'Sin récord todavía' : fact('Récord ', best.toFixed(1), ' ppm')];
  if (goal) facts.push(fact('Objetivo ', goal.ppm, ` ppm con ${goal.accuracy}%`));
  facts.push(fact('Completadas ', done.count, ` de ${done.total}`));
  $('facts').replaceChildren(...facts);
}

function goHome() {
  show('home');
  choose({});
}

// ---------------------------------------------------------------- Partida

async function startGame() {
  if (game || $('dialog').open) return;
  // Se reserva ya: dos clics seguidos no pueden empezar dos partidas.
  const current = game = {
    phrase: '', typed: [], position: 0, lastWrong: '', counting: true, waiting: true, queue: [],
    rival: null, meanLength: 0, face: 'happy', correct: 0, keystrokes: 0, streak: 0, bestStreak: 0, phrases: 0, closed: 0, startedAt: 0, done: null,
    stampedUntil: 0,
  };
  hideStamp();
  try {
    const info = await call('start');
    if (game !== current) return;
    Object.assign(current, { timed: info.timed, length: info.length, done: info.done, rival: info.rival, meanLength: info.mean_length });
    $('rival-name').textContent = info.rival?.name ?? '';
    capsLock = info.caps_lock;
    show('play');
    setPhrase(info.phrase);
    current.waiting = false;
    paintStreak();
    tick();
    runCountdown(current);
    $('catcher').focus();
  } catch (error) { fail(error); }
}

function runCountdown(current) {
  const steps = [...COUNTDOWN_STEPS];
  const step = () => {
    if (game !== current) return;
    const text = steps.shift() ?? '¡Ya!';
    current.counting = text !== '¡Ya!';
    $('countdown').replaceChildren(make('span', {}, text));
    $('countdown').hidden = false;
    if (current.counting) setTimeout(step, COUNTDOWN_MS);
    else setTimeout(() => { if (game === current) $('countdown').hidden = true; }, GO_MS);
  };
  step();
}

function setPhrase(phrase) {
  Object.assign(game, { phrase, typed: [], position: 0, lastWrong: '' });
  const words = phrase.match(/\S+\s*|\s+/g).map((word) => make('span', {}, ...[...word].map((char) => make('i', {}, char))));
  $('phrase').replaceChildren(...words);
  game.letters = $('phrase').querySelectorAll('i');
  game.letters[0].classList.add('cursor');
  pointNextKey(phrase[0]);
}

const seconds = () => {
  if (!game.startedAt) return 0;
  const elapsed = (performance.now() - game.startedAt) / 1000;
  return game.timed ? Math.min(elapsed, game.length) : elapsed;
};

// Lo que llega mientras Python da la frase siguiente espera su turno: no se
// pierde ninguna pulsacion aunque teclees sin parar entre frase y frase.
function typeText(text) {
  if (!game || game.counting) return;
  if (game.waiting) { game.queue.push(text); return; }
  if (!game.startedAt) game.startedAt = performance.now();
  if (game.timed && seconds() >= game.length) { finishGame(true); return; }

  game.typed.push(text);
  const target = game.phrase[game.position];
  if (text === target) hit(target);
  else miss(text);
}

function hit(target) {
  const letter = game.letters[game.position];
  letter.className = 'done';
  game.lastWrong = '';
  game.keystrokes++;
  game.correct++;
  game.position++;
  game.streak++;
  game.bestStreak = Math.max(game.bestStreak, game.streak);
  lightKeys(target, 'hit', HIT_MS);
  paintStreak();
  if (game.position < game.phrase.length) {
    game.letters[game.position].classList.add('cursor');
    pointNextKey(game.phrase[game.position]);
  } else {
    game.phrases++;
    nextPhrase();
  }
}

function miss(text) {
  // La misma tecla equivocada mantenida cuenta una vez, como en Python.
  if (text === game.lastWrong) return;
  game.lastWrong = text;
  game.keystrokes++;
  game.streak = 0;
  const letter = game.letters[game.position];
  letter.classList.remove('wrong');
  void letter.offsetWidth;
  letter.classList.add('wrong');
  setTimeout(() => letter.classList.remove('wrong'), FLASH_MS);
  if (text.length === 1) lightKeys(text, 'miss', FLASH_MS);
  paintStreak();
  showFace('oops');
}

async function nextPhrase() {
  const current = game;
  current.closed++;
  pointNextKey('');
  if (!current.timed && current.closed >= current.length) { finishGame(true); return; }
  current.waiting = true;
  try {
    const typed = current.typed;
    current.typed = [];
    const info = await call('next_phrase', typed);
    if (game !== current) return;
    current.done = info.done;
    setPhrase(info.phrase);
    if (info.marked) showStamp();
    current.waiting = false;
    tick();
    for (const text of current.queue.splice(0)) typeText(text);
  } catch (error) { fail(error); }
}

// Avisa de que la frase anterior ha quedado completada sin frenar: la siguiente ya
// esta puesta. Se esconde y se ensena para que la animacion empiece de nuevo.
let stampTimer = 0;
function showStamp() {
  hideStamp();
  void $('stamp').offsetWidth;
  $('stamp').hidden = false;
  game.stampedUntil = performance.now() + STAMP_MS;
  stampTimer = setTimeout(hideStamp, STAMP_MS);
}

function hideStamp() {
  clearTimeout(stampTimer);
  $('stamp').hidden = true;
}

function skipPhrase() {
  if (!game || game.counting || game.waiting) return;
  game.streak = 0;
  paintStreak();
  nextPhrase();
}

async function finishGame(reachedEnd) {
  const current = game;
  if (!current) return;
  const elapsed = seconds();
  game = null;
  $('countdown').hidden = true;
  try {
    const result = await call('finish', current.typed, elapsed, reachedEnd);
    if (!result) { goHome(); return; }
    showResult(result, current);
  } catch (error) { fail(error); }
}

// La pide Python al cerrar la ventana, para guardar la partida a medias.
function leaveGame() {
  if (!game) return null;
  const left = { typed: game.typed, seconds: seconds() };
  game = null;
  return left;
}

function paintStreak() {
  $('streak').textContent = `Racha ${game.streak}`;
  $('streak-bar').style.width = `${Math.min(100, game.streak * 2)}%`;
  const cheering = game.streak >= STREAK_CHEER && game.streak % STREAK_CHEER < 6;
  showFace(cheering ? 'cheer' : 'happy');
}

function showFace(face) {
  game.face = face;
  setMascot($('play-mascot'), face);
  moveGame();
}

// Por donde vas, de 0 a 1. En contrarreloj la meta es lo que escribirias en ese tiempo
// al ritmo de tu rival: llegar antes de que se acabe es ganarle. En frases es acabarlas,
// contando las que aun no han salido con la longitud media de su bloque.
function moveGame() {
  const pace = (game.rival?.ppm ?? LONE_PPM) * 5 / 60;
  const left = game.waiting ? 0 : game.phrase.length - game.position;
  const toCome = game.length - game.closed - (game.waiting ? 0 : 1);
  const goal = game.timed ? pace * game.length : game.correct + left + toCome * game.meanLength;
  const part = (chars) => Math.min(1, chars / Math.max(1, goal));
  moveScene(part(game.correct), game.rival ? part(pace * seconds()) : null, game.face);
}

// Repaso cada `TICK_MS`: crono, ppm y avisos. En contrarreloj, tambien el final.
function tick() {
  if (!game || screen !== 'play') return;
  const elapsed = seconds();
  const left = game.length - elapsed;
  if (game.timed) setFigure('progress', game.phrases, game.phrases === 1 ? 'frase' : 'frases');
  else setFigure('progress', `Frase ${Math.min(game.closed + 1, game.length)}`, `de ${game.length}`);
  setFigure('clock', (game.timed ? left : elapsed).toFixed(1), 's');
  $('clock').classList.toggle('warn', game.timed && left <= WARN_SECONDS && left > DANGER_SECONDS);
  $('clock').classList.toggle('danger', game.timed && left <= DANGER_SECONDS);
  setFigure('ppm', elapsed >= MIN_PPM_SECONDS ? (game.correct / 5 / (elapsed / 60)).toFixed(0) : '0', 'ppm');
  moveGame();
  paintNotice();
  if (game.timed && game.startedAt && left <= 0) finishGame(true);
}
setInterval(tick, TICK_MS);

let pasteUntil = 0;
function paintNotice() {
  const focused = document.hasFocus() && document.activeElement === $('catcher');
  let parts = [SKIP_HINT];
  if (game.done) {
    const fresh = performance.now() < game.stampedUntil;
    const total = `Completadas ${game.done.count} de ${game.done.total}${fresh ? ' +1' : ''}`;
    parts = [`${SKIP_HINT} · `, make('span', { class: fresh ? 'tally fresh' : 'tally' }, total)];
  }
  let alert = true;
  if (!focused) parts = [FOCUS_NOTICE];
  else if (capsLock) parts = [CAPS_NOTICE];
  else if (performance.now() < pasteUntil) parts = [PASTE_NOTICE];
  else alert = false;
  // Solo se repinta si cambia: si no, el brillo del contador volveria a empezar.
  const text = parts.map((part) => part.textContent ?? part).join('');
  if ($('notice').textContent !== text) $('notice').replaceChildren(...parts);
  $('notice').classList.toggle('alert', alert);
}

// ---------------------------------------------------------------- Resultado

function resultTitle(result) {
  if (!result.completed) return 'Partida incompleta';
  if (result.is_record) return '¡Nuevo récord!';
  if (result.goal?.met) return '¡Objetivo cumplido!';
  return '¡Bien jugado!';
}

function resultDetail(result) {
  const played = `${count(result.phrases, 'frase completa', 'frases completas')}, `
    + `${count(result.keystrokes, 'pulsación', 'pulsaciones')} en ${result.seconds.toFixed(1)} s`;
  return result.completed ? played : `${played}. No cuenta para récords ni medias`;
}

function recordText(result) {
  if (result.best === null) return result.completed ? 'Es tu primera marca con estos ajustes: ya tienes algo que batir.' : '';
  if (!result.is_record) return '';
  // Se restan las cifras que se ven: con los decimales ocultos no cuadraria con las barras.
  const gain = (result.ppm.toFixed(1) - result.best.toFixed(1)).toFixed(1);
  return gain > 0 ? `Le has sacado ${gain} ppm a tu récord.` : 'Has superado tu récord por menos de una décima.';
}

function goalText({ ppm, accuracy, met, lacking }) {
  const goal = `${ppm} ppm con ${accuracy}%`;
  return met ? `Objetivo cumplido: ${goal}.` : `Objetivo de ${goal}: falta ${lacking.join(' y ')}.`;
}

function doneText({ marked, done }) {
  const total = `${done.count} de ${done.total}`;
  if (!marked) return `Frases completadas: ${total}.`;
  return `Has completado ${count(marked, 'frase', 'frases')} en esta partida. Llevas ${total}.`;
}

function setLine(id, text) {
  $(id).textContent = text;
  $(id).hidden = !text;
}

function showResult(result, played) {
  show('result');
  resultShownAt = performance.now();
  const happy = result.is_record || Boolean(result.goal?.met);
  $('result-title').textContent = resultTitle(result);
  $('result-title').focus();
  setMascot($('result-mascot'), happy ? 'cheer' : 'happy');
  $('result-detail').textContent = resultDetail(result);
  $('result-accuracy').textContent = `${result.accuracy.toFixed(1)}%`;
  $('result-errors').textContent = result.errors;
  $('result-errors-label').textContent = result.errors === 1 ? 'Error' : 'Errores';
  $('result-streak').textContent = played.bestStreak;
  paintBars(result);
  setLine('result-record', recordText(result));
  setLine('result-goal', result.goal ? goalText(result.goal) : '');
  setLine('result-done', result.done ? doneText(result) : '');
  $('marks').hidden = [...$('marks').children].every((child) => child.hidden);
  paintMissed(result.missed);
  paintConfetti(result.is_record);
  countUp(result.ppm);
  if (result.warning) alertBox(result.warning);
  if (result.block) {
    alertBox(`Has completado todas las frases de ${result.block}.\n\n`
      + 'El bloque vuelve a empezar: todas sus frases cuentan otra vez como pendientes.');
  }
}

function paintBars({ ppm, best }) {
  $('bars').hidden = best === null;
  if (best === null) return;
  const top = Math.max(ppm, best, 1);
  $('bars').replaceChildren(...[['Ahora', ppm, 'mine'], ['Récord', best, '']].flatMap(([name, value, className]) => {
    const bar = make('b', { class: className });
    bar.style.width = `${100 * value / top}%`;
    return [make('span', {}, name), make('i', {}, bar), make('b', {}, value.toFixed(1))];
  }));
}

function paintMissed(missed) {
  $('missed-card').hidden = !missed.length;
  $('missed').replaceChildren(...missed.map(({ key, misses, presses }) => (
    make('div', {}, makeKeycap(key), `${misses} de ${presses}`))));
}

function paintConfetti(wanted) {
  const colors = [['--main', '--main-ink'], ['--sel', '--sel-ink'], ['--card', '--ink']];
  const letters = [...'LATECLJUSÑ'];
  $('confetti').replaceChildren(...Array.from({ length: wanted ? 26 : 0 }, (_, i) => {
    const piece = make('b', {}, letters[i % letters.length]);
    const [back, ink] = colors[i % colors.length];
    piece.style.cssText = `left:${(i * 37) % 100}%;background:var(${back});color:var(${ink});animation-delay:${(i * .13) % 1.9}s`;
    return piece;
  }));
}

function countUp(ppm) {
  const from = performance.now();
  const step = () => {
    const part = calm.matches ? 1 : Math.min(1, (performance.now() - from) / 900);
    $('result-ppm').textContent = (ppm * (1 - (1 - part) ** 3)).toFixed(1);
    if (part < 1 && performance.now() - from < 2000) requestAnimationFrame(step);
  };
  step();
}

// ---------------------------------------------------------------- Teclas y clics

// Se escucha el texto que entra y no las teclas: una tilde llega ya compuesta
// con su letra, y AltGr no hay que distinguirlo de Control y Alt.
$('catcher').addEventListener('beforeinput', (event) => {
  if (event.inputType === 'insertCompositionText') return;
  event.preventDefault();
  if (event.inputType === 'insertText' && event.data) typeText(event.data);
  else if (event.inputType === 'insertFromPaste') pasteUntil = performance.now() + 2500;
});
$('catcher').addEventListener('compositionend', (event) => {
  $('catcher').value = '';
  if (event.data) typeText(event.data);
});

for (const type of ['keydown', 'keyup']) {
  document.addEventListener(type, (event) => { capsLock = event.getModifierState('CapsLock'); }, true);
}

document.addEventListener('keydown', (event) => {
  if (event.key === 'F5') event.preventDefault();
  if ($('dialog').open) return;
  if (screen === 'play') {
    if (event.key === 'Tab') {
      event.preventDefault();
      // Una frase por pulsacion: mantenida se saltaria varias.
      if (!event.repeat) skipPhrase();
    } else if (event.key === 'Escape') finishGame(false);
    return;
  }
  if (screen !== 'home' && screen !== 'result') {
    if (event.key === 'Escape') goHome();
    return;
  }
  const onButton = document.activeElement?.matches('button, input');
  const start = event.key === 'F5' || (event.key === 'Enter' && !onButton);
  if (event.repeat || (screen === 'result' && performance.now() - resultShownAt < RESULT_LOCK_MS)) {
    if (event.key === 'Enter' || event.key === ' ') event.preventDefault();
    return;
  }
  if (start) startGame();
  else if (event.key === 'Escape' && screen === 'result') goHome();
});

// Jugando, el foco es siempre de la frase: un clic en otro sitio no se lo quita.
$('play').addEventListener('mousedown', (event) => {
  event.preventDefault();
  $('catcher').focus();
});
window.addEventListener('focus', () => { if (screen === 'play') $('catcher').focus(); });
for (const type of ['contextmenu', 'dragstart', 'drop', 'dragover']) {
  document.addEventListener(type, (event) => event.preventDefault());
}

// El juego ya se adapta a la ventana: el zoom de la rueda solo lo descuadraria.
document.addEventListener('wheel', (event) => { if (event.ctrlKey) event.preventDefault(); }, { passive: false });

$('leave').addEventListener('click', () => finishGame(false));
$('play-button').addEventListener('click', startGame);
$('again').addEventListener('click', startGame);
$('back').addEventListener('click', goHome);
for (const button of document.querySelectorAll('.back')) button.addEventListener('click', goHome);
$('open-history').addEventListener('click', openHistory);
$('open-progress').addEventListener('click', openProgress);
$('version').addEventListener('click', openReadme);
$('accents').addEventListener('change', (event) => choose({ tildes: event.target.checked }));
$('pending').addEventListener('change', (event) => choose({ pendientes: event.target.checked }));
for (const card of document.querySelectorAll('.mode')) {
  card.addEventListener('click', () => choose({ modo: card.dataset.mode }));
}

// ---------------------------------------------------------------- Arranque

async function boot() {
  const info = await call('load');
  makeChoices('counts', info.counts, (value) => value, (value) => choose({ modo: 'Frases', frases: Number(value) }));
  makeChoices('durations', info.durations, (value) => `${value} s`, (value) => choose({ modo: 'Contrarreloj', duracion: Number(value) }));
  makeChoices('tolerances', info.tolerances, (value) => value, (value) => choose({ fallos: Number(value) }));
  const names = Object.fromEntries(info.levels.map(({ key, label }) => [key, label]));
  makeChoices('levels', Object.keys(names), (value) => names[value], (value) => choose({ nivel: value }));
  buildStyles(info.styles);
  $('version').textContent = `Versión ${info.version} · Léeme`;
  choice = info.choice;
  paintChoice();
  paintFacts(info.overview);
  show('home');
  info.warnings.forEach(alertBox);
}

$('logo').replaceChildren(...['La', 'Tecla', 'Justa'].map((word) => (
  make('b', { 'aria-hidden': 'true' }, ...[...word].map((letter) => make('span', {}, letter))))));
for (const place of document.querySelectorAll('#home-mascot, .empty .mascot')) setMascot(place, 'happy');
buildKeyboard($('keyboard'));
buildFilters();
paintScene();
window.addEventListener('resize', paintScene);
if (window.pywebview?.api?.load) boot();
else window.addEventListener('pywebviewready', boot, { once: true });
