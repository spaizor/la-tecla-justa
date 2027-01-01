# La Tecla Justa

*[Versión en español](README.md)*

**A typing game for Windows, with Spanish sentences.** Practise speed and accuracy by typing
sentences in Spanish. In La Tecla Justa (Spanish for *just the right key*) only the right key
types: if you get it wrong, the miss is counted, the character flashes and the cursor does not
move until you hit the correct key. There is no backspace, so a mistake cannot be erased and the
accuracy measures what you really typed.

- No installer: unzip it and open it, no Python needed.
- Sentences with or without accents, in three levels.
- Three styles to choose from: toy keyboard, arcade and paper tale.
- Progress charts, personal goal and the keys you miss the most.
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

![A game in the toy keyboard style](capturas/juguete.png)

![The same game in the arcade style, racing against the record](capturas/recreativa.png)

![The same game in the paper tale style](capturas/papel.png)

![Progress screen with the charts and the goal](capturas/progresion.png)

The games shown are sample data.

## Features

### Playing

- **Sentences mode** (*Frases*): type 1, 3, 5 or 10 sentences in a row. The game ends when you
  finish the last one.
- **Time trial** (*Contrarreloj*): one sentence after another for 30, 60 or 120 seconds. The clock
  starts with your first keystroke.
- **Three levels**: *Fácil* (easy), *Normal* and *Difícil* (hard), with three hundred sentences
  each. The hard one includes figures, symbols, paths and email addresses.
- **With or without accents**: *Escribir con tildes* (type with accents) chooses between the same
  sentences with or without accents. It is off by default, because accents need dead keys and lower
  your accuracy. The ñ is always kept: it is a letter with its own key, not an accent.
- **Three styles**: *Teclado de juguete* (toy keyboard), *Recreativa* (arcade: you race against your
  record or, if you have none yet, against your goal) and *Cuento de papel* (paper tale: a path you
  walk as you type). They change the looks, not the rules or the results.
- **You type on the sentence itself**, with no separate box: what you have typed changes colour, with
  a cursor on the next character and a flash on the one you missed.
- **On-screen keyboard**: it points at the next key, with its Shift, Alt Gr or accent. The paper tale
  does not have it: the path goes there.
- **No repeated sentences**: they come out like cards from a deck. None is repeated until all three
  hundred of its level and variant have come out, and then a new round starts. This is remembered
  between games.
- **Pending sentences only** (*Solo frases pendientes*): with this option, each sentence you type
  without a single mistake is completed and stops coming out; the ones you miss or skip keep
  coming. You can allow up to five mistakes per sentence and still count it (*Fallos permitidos por
  frase*). When you complete one, a stamp says so and the counter goes up. When you complete all
  three hundred of a block, the game tells you and the block starts over.
- **No cheating**: you cannot paste text or select the sentence.
- **Warnings while you play**: if Caps Lock is on, or your keystrokes are not reaching the game, it
  says so below the sentence.
- **Remembers your choices**: mode, level, number of sentences, duration, style, both options and the
  allowed mistakes are kept from one session to the next.

### Seeing how you are doing

- **Live**: words per minute (*ppm*), time and streak of correct keys in a row (*racha*).
- **Result at the end**: speed, accuracy, mistakes and best streak. It compares the game with your
  record for the same mode, level, accent variant and length (number of sentences or duration), tells
  you whether you met your goal (or what was missing) and shows the three keys you missed the most.
- **History** (*Historial*): your last two hundred games with their date, mode, level, length, words
  per minute, accuracy, mistakes, sentences and time. Your best game for each mode, level, accent
  variant and length is kept even if it is older. Games that reach your current goal have a star.
- **Incomplete games**: the ones you cut short with *Terminar* (finish), with Esc or by closing the
  window, or those where you skip more than half of the sentences, are saved as incomplete
  (*Incompleta*) and do not count towards records, averages or the goal.
- **Progress** (*Progresión*): speed and accuracy game by game, in two charts with the same timeline,
  with the average of the last five and the trend. Hover over them, or use the arrow keys, to see the
  figures of each game. Below there is a breakdown of averages and best results by mode, level and
  accents. You can filter by all three, because your speed in *Fácil* without accents and in
  *Difícil* with them are not comparable.
- **Goal** (*Objetivo*): set a speed and an accuracy to reach. It is drawn as a line on each chart,
  and the game counts how many of your last ten games reach both figures at once.
- **Weak keys** (*Teclas flojas*): the keys with the highest miss rate in your games. Upper and lower
  case count as the same key; accented vowels are listed separately, because there the mistake is
  usually in the dead key.
- **Completed sentences** (*Frases completadas*): how many you have done for each level and variant
  with *Solo frases pendientes*.

### Help at hand

- Clicking the version, at the bottom left of the home screen, opens the Spanish README inside the
  game. Links to web pages open in your browser.

## Requirements

- Windows 10 or 11.
- **Microsoft Edge WebView2**, the Windows component that draws the window. It comes with Windows 11
  and with almost every Windows 10; if it is missing, the game tells you and says
  [where to get it](https://developer.microsoft.com/microsoft-edge/webview2), for free.
- A window of **860 x 500** or larger, after Windows scaling. The whole game grows or shrinks with it.
- A **Spanish** keyboard, for the ñ and the accents.
- To run it from the source code: **Python 3.13**.

## How to play

1. Choose the **mode**, with its number of sentences or its duration, and the **level**.
2. Turn on **Escribir con tildes** if you want the sentences with accents, and **Solo frases
   pendientes** if you only want the ones you have not completed yet. **Fallos permitidos por frase**
   sets how many mistakes a sentence may have and still be completed.
3. Choose the **style** (*Estilo*) you like best, at the bottom right.
4. Click **Jugar** (play), or press Enter or F5. It starts after a countdown.
5. Type the sentence. Only the right key moves forward.
6. If you get stuck on a sentence, press Tab to skip it. It does not count as completed.
7. Click **Terminar** (or press Esc) to finish early.
8. See the result and click **Otra partida** (another game) to play again with the same choices, or
   **Cambiar modo** (change mode) to go back to the home screen. From there you can open the history
   (**Historial**) and your progress (**Progresión**).

### Keyboard shortcuts

| Key | What it does |
|---|---|
| F5 or Enter | Start a game |
| Esc | End the current game, or go back to the home screen |
| Tab | Skip the current sentence |
| Arrow keys | Move through the games in the progress charts |

### The history

- The **✕** on each row deletes that game, after asking you to confirm.
- To start from scratch, delete `historial_partidas.json` by hand (see
  [Privacy and data](#privacy-and-data)).

## Privacy and data

La Tecla Justa does not connect to the internet. Everything it saves goes in the same folder as the
program (next to `main.py` or the `.exe`):

- `historial_partidas.json`: your last two hundred games, with the count of keystrokes and misses per
  key. It is saved safely: if the power goes out halfway through, the previous history stays intact.
  If the file turns out to be damaged, it is set aside as `historial_partidas.json.bak` (with a
  number if there was already one) and the game tells you when it opens, instead of overwriting it.
- `ajustes.json`: your goal, your style, your last choices, the sentences that have already come out and the ones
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
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python main.py
```

To play you only need `pywebview`; the rest of `requirements.txt` is what `pywebview` needs and what is
used for the tests and for building the `.exe`. The tests are run like this:

```powershell
.venv\Scripts\python -m pytest tests/
```

With `python -m pytest` on purpose: that is what puts the project folder on the import path.

### Build the .exe

```powershell
.venv\Scripts\pyinstaller build.spec
```

This creates the `dist\La Tecla Justa` folder, with `La Tecla Justa.exe` inside, which runs without
Python installed.

## How it works inside

The window is a page (HTML, CSS and JavaScript, with no libraries) inside `pywebview`, which shows it
with the WebView2 that comes with Windows. The page is opened as a file, with no server, and is not
allowed to request anything from outside: even the fonts are included. The rules, the files and the
maths belong to Python: the page sends it the keys pressed in each sentence, and Python goes over them
before saving anything.

A whole game fits in two counters, keystrokes and mistakes, because what you have typed is always a
correct piece of the sentence: accuracy is their ratio, and words per minute come from the correct
keystrokes, with the standard convention of 5 keystrokes per word. File names and comments in the
code are in Spanish.

| File | What it does |
|---|---|
| `main.py` | Start-up: opens the window and logs when the game opens and closes |
| `app/ventana.py` | The window, its size and closing it without losing the game |
| `app/api.py` | What the page asks Python for: playing, saving and looking things up |
| `app/informes.py` | What the history, the progress and the README screens show |
| `core/partida.py` | One game: which sentences come out, the count and the result |
| `core/frases.py` | The sentences: with and without accents, in three levels |
| `core/metricas.py` | Count of keystrokes and mistakes, accuracy and words per minute |
| `core/historial.py` | Reads and writes the game history |
| `core/estadisticas.py` | Averages, series, trend, record, goal and weak keys |
| `core/ajustes.py` | Reads and writes `ajustes.json` |
| `core/sorteo.py` | Draws sentences without repeating any until the round is over |
| `core/ficheros.py` | Safe saving of the JSON files |
| `web/` | The page: screens, typing mechanics, charts, the three styles and the fonts |
| `utils/` | Paths (also valid inside the `.exe`), log, name and version, Windows queries and reading and parsing the Spanish README |
| `tests/` | Automated tests for `core/`, `app/` and part of `utils/` |
| `build.spec` | PyInstaller recipe to build the `.exe` |

## Version history

The version history is in the [Spanish README](README.md#historial-de-versiones).

## License

[MIT](LICENSE): you may use, copy, modify and distribute it freely, keeping the license notice.

The fonts in `web/fuentes/` belong to their authors (Fredoka, Grandstander, Jersey 15, Nunito and VT323)
and come with the SIL Open Font License, which is next to each one.
