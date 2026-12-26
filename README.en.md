# La Tecla Justa

*[Versión en español](README.md)*

**A typing game for Windows, with Spanish sentences.** Practise speed and accuracy by typing
sentences in Spanish. In La Tecla Justa (Spanish for *just the right key*) only the right key
types: if you get it wrong, the miss is counted, the character flashes red and the cursor does not
move until you hit the correct key. There is no backspace, so a mistake cannot be erased and the
accuracy measures what you really typed.

- No installer: unzip it and open it, no Python needed.
- Sentences with or without accents, in three levels.
- Progress chart, personal goal and the keys you miss the most.
- It does not connect to the internet.

The interface and the sentences are only in Spanish. This page gives the Spanish name of each
button and option, with its meaning.

## Download

1. Get the ZIP from the [latest release](https://github.com/spaizor/la-tecla-justa/releases/latest).
2. Unzip it into a folder of your own, such as *Documents* (not *Program Files*).
3. Open `La Tecla Justa.exe`, keeping it together with the other files in its folder.

The `.exe` is not signed, so the first time Windows may show the blue SmartScreen warning: click
*More info* → *Run anyway*.

To move to a new version without losing your data, copy `historial_partidas.json` and
`ajustes.json` from the old folder to the new one.

You can also [run it from the source code](#run-it-from-the-source-code).

## Screenshots

![Main window in the middle of a game](capturas/partida.png)

![Progress window with the chart, the goal and the weak keys](capturas/progresion.png)

The games shown are sample data.

## Features

### Playing

- **Sentences mode** (*Frases*): type 1, 3, 5 or 10 sentences in a row. The game ends when you
  finish the last one.
- **Time trial** (*Contrarreloj*): one sentence after another for 30, 60 or 120 seconds. The clock
  starts with your first keystroke.
- **Three levels**: *Fácil* (easy), *Normal* and *Difícil* (hard), with three hundred sentences
  each. The hard one includes figures, symbols, paths and email addresses.
- **With or without accents**: the *Escribir con tildes* (type with accents) box chooses between the
  same sentences with or without accents. It is off by default, because accents need dead keys and
  lower your accuracy. The ñ is always kept: it is a letter with its own key, not an accent.
- **You type on the sentence itself**, with no separate box: green up to where you are, a cursor on
  the next character and a red flash on the one you missed.
- **No repeated sentences**: they come out like cards from a deck. None is repeated until all three
  hundred of its level and variant have come out, and then a new round starts. This is remembered
  between games.
- **Pending sentences only** (*Solo frases pendientes*): with this box ticked, each sentence you type
  without a single mistake is completed and stops coming out; the ones you miss or skip keep
  coming. When you complete all three hundred of a block, the game tells you and the block starts
  over.
- **No cheating**: you cannot paste text or select the sentence.
- **Warnings while you play**: if Caps Lock is on, or your keystrokes are not reaching the game, it
  says so below the sentence.
- **Remembers your choices**: mode, level, number of sentences, duration and both boxes are kept
  from one session to the next.

### Seeing how you are doing

- **Live metrics**: words per minute (*ppm*), accuracy, mistakes and total keystrokes.
- **Summary at the end**: it tells you if the game is a record among those with the same mode, level,
  accent variant and length (number of sentences or duration), whether you met your goal (or what
  was missing) and the three keys you missed the most.
- **History**: keeps your last two hundred games with their date, mode, level, words per minute,
  accuracy, mistakes, sentences and duration. The table shows the last twenty. Your best game for
  each mode, level, accent variant and length is kept even if it is older. Games that reach your
  current goal are shown in yellow.
- **Incomplete games**: the ones you cut short with *Finalizar* (finish), with Esc or by closing the
  window, or those where you skip more than half of the sentences, are saved with an asterisk and do
  not count towards records, averages or the goal.
- **Progress window** (*Ver progresión*): charts speed and accuracy game by game, each on its own
  scale, with the average of the last five, the trend and a breakdown of averages and best results
  by mode, level and accents. You can filter by all three, because your speed in *Fácil* without
  accents and in *Difícil* with them are not comparable.
- **Goal** (*Objetivo*): set a speed and an accuracy to reach. It is drawn as a line on the chart,
  and the game counts how many of your last ten games reach both figures at once.
- **Weak keys** (*Teclas flojas*): the keys with the highest miss rate in your games. Upper and lower
  case count as the same key; accented vowels are listed separately, because there the mistake is
  usually in the dead key.
- **Completed sentences** (*Frases completadas*): how many you have done for each level and variant
  with the *Solo frases pendientes* box.

### Help at hand

- Clicking the version, at the top right, opens the Spanish README inside the game.

## Requirements

- Windows 10 or 11.
- A screen of **1280 x 720** or larger, after Windows scaling: a 1920 x 1080 laptop at 150% is
  exactly that. The window adjusts to the screen when it opens, and on smaller screens everything
  is scaled down to fit.
- A **Spanish** keyboard, for the ñ and the accents.
- To run it from the source code: **Python 3.13** (with Tkinter, which comes with the python.org
  installer).

## How to play

1. Choose the **mode** (*Modo*), the **level** (*Nivel*) and, depending on the mode, the number of
   sentences or the duration.
2. Tick **Escribir con tildes** if you want the sentences with accents, and **Solo frases
   pendientes** if you only want the ones you have not yet typed without mistakes.
3. Click **Iniciar partida** (start game) or press F5. It starts after a three-second countdown.
4. Type the sentence. Only the right key moves forward.
5. If you get stuck on a sentence, press Tab to skip it. It does not count as completed.
6. Click **Finalizar** (or press Esc) to finish early.
7. See the result in the metric cards and in the history table, and click **Ver progresión** to see
   how all your games have evolved.

### Keyboard shortcuts

| Key | What it does |
|---|---|
| F5 | Start a game |
| Esc | End the current game, or close the progress or README window |
| Tab | Skip the current sentence |

### The history

- **Limpiar tabla** (clear table) only clears what you see; the same button shows it again, and the
  games also come back when you finish the next one or reopen the game. They are still saved.
- **Borrar partida** (delete game) does remove the selected row from the history, after asking you to
  confirm.
- To start from scratch, delete `historial_partidas.json` by hand (see
  [Privacy and data](#privacy-and-data)).

## Privacy and data

La Tecla Justa does not connect to the internet. Everything it saves goes in the same folder as the
program (next to `main.py` or the `.exe`):

- `historial_partidas.json`: your last two hundred games, with the count of keystrokes and misses per
  key. It is saved safely: if the power goes out halfway through, the previous history stays intact.
  If the file turns out to be damaged, it is set aside as `historial_partidas.json.bak` (with a
  number if there was already one) and the game tells you when it opens, instead of overwriting it.
- `ajustes.json`: your goal, your last choices, the sentences that have already come out and the ones
  you have completed. If you delete it, all of that is lost and the sentences start over. If it
  turns out to be damaged, it is set aside as `ajustes.json.bak` and the game tells you when it
  opens, just like the history.
- `info.log`: an activity log (when the game opens and closes, games and errors), to find out what
  happened if something goes wrong.

## Known limitations

- With **two monitors at different scaling**, text may look slightly blurry on the secondary one: the
  game uses the scaling of the main one.
- **Made for a Spanish keyboard.** With another layout there may be no way to type the ñ or some
  symbols: as there is no backspace, the sentence stays stuck on that character until you skip it
  with Tab.
- **Data is kept next to the program**, so it has to be in a folder you can write to (not *Program
  Files*). If it cannot write there, the game tells you when it opens and works without saving
  anything.
- **One window per folder**: opening the game again brings the one already open to the front.
- `info.log` grows with every game and is not trimmed automatically; you can safely delete it.
- The interface is only in Spanish.
- Only tested on Windows 11.

## Run it from the source code

```powershell
git clone https://github.com/spaizor/la-tecla-justa.git
cd la-tecla-justa
py -3.13 -m venv .venv
.venv\Scripts\python main.py
```

The game needs nothing else installed. The dependencies in `requirements.txt` are only for the tests
and for building the `.exe`:

```powershell
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python -m pytest tests/
```

The tests are run with `python -m pytest` on purpose: that is what puts the project folder on the
import path.

### Build the .exe

```powershell
.venv\Scripts\pyinstaller build.spec
```

This creates the `dist\La Tecla Justa` folder, with `La Tecla Justa.exe` inside, which runs without
Python installed.

## How it works inside

It is a Tkinter window with no external libraries: the progress chart is drawn by hand on a `Canvas`.
A whole game fits in two counters, keystrokes and mistakes, because what you have typed is always a
correct piece of the sentence: accuracy is their ratio, and words per minute come from the correct
keystrokes, with the standard convention of 5 keystrokes per word. File names and comments in the
code are in Spanish.

| File | What it does |
|---|---|
| `main.py` | Start-up: opens the window and logs when the game opens and closes |
| `core/frases.py` | The sentences: with and without accents, in three levels |
| `core/metricas.py` | Count of keystrokes and mistakes, accuracy and words per minute |
| `core/historial.py` | Reads and writes the game history |
| `core/estadisticas.py` | Averages, series, trend, record, goal and weak keys |
| `core/ajustes.py` | Reads and writes `ajustes.json` |
| `core/sorteo.py` | Draws sentences without repeating any until the round is over |
| `core/ficheros.py` | Safe saving of the JSON files |
| `ui/app.py` | Main window, game modes and typing mechanics |
| `ui/progreso.py` | Progress window: chart and breakdown |
| `ui/theme.py` | Colours, fonts and styles |
| `ui/ventana.py` | Windows scaling and window sizes |
| `utils/` | Paths (also valid inside the `.exe`), log, version, Windows queries and reading the Spanish README |
| `tests/` | Automated tests for all of `core/`, the calculations in `ui/ventana.py` and part of `utils/` |
| `build.spec` | PyInstaller recipe to build the `.exe` |

## Version history

The version history is in the [Spanish README](README.md#historial-de-versiones).

## License

[MIT](LICENSE): you may use, copy, modify and distribute it freely, keeping the license notice.
