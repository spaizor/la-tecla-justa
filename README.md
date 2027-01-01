# La Tecla Justa

*[English version](README.en.md)*

**Juego de mecanografía para Windows.** Practica velocidad y precisión escribiendo frases en
español. Aquí solo escribe la tecla justa: si te equivocas, el fallo se apunta, el carácter
destella y el cursor no avanza hasta que aciertes. No hay retroceso, así que un error
cometido ya no se puede borrar y la precisión mide lo que de verdad has tecleado.

- Sin instalador: se descomprime y se abre, sin necesidad de tener Python.
- Frases con tildes o sin ellas, en tres niveles.
- Tres estilos a elegir: teclado de juguete, recreativa y cuento de papel.
- Gráficas de progreso, objetivo personal y teclas que más fallas.
- No se conecta a internet.

## Descarga

1. Baja el ZIP de la [última versión](https://github.com/spaizor/la-tecla-justa/releases/latest).
2. Descomprímelo en una carpeta tuya, como *Documentos* (no en *Archivos de programa*).
3. Abre `La Tecla Justa.exe`, sin separarlo del resto de ficheros de su carpeta.

Como el `.exe` no está firmado, la primera vez Windows puede enseñar el aviso azul de SmartScreen:
pulsa *Más información* → *Ejecutar de todas formas*.

Para pasar a una versión nueva sin perder tus datos, copia `historial_partidas.json` y
`ajustes.json` de la carpeta antigua a la nueva.

También se puede [ejecutar desde el código](#ejecutarlo-desde-el-código).

## Capturas

![Partida con el estilo teclado de juguete](capturas/juguete.png)

![La misma partida con el estilo recreativa, en carrera contra el récord](capturas/recreativa.png)

![La misma partida con el estilo cuento de papel](capturas/papel.png)

![Pantalla de progresión con las gráficas y el objetivo](capturas/progresion.png)

Las partidas que se ven son datos de ejemplo.

## Características

### Jugar

- **Modo frases**: escribe 1, 3, 5 o 10 frases seguidas. La partida termina al completar la
  última.
- **Modo contrarreloj**: frases encadenadas durante 30, 60 o 120 segundos. El tiempo arranca con
  la primera pulsación.
- **Tres niveles**: *Fácil*, *Normal* y *Difícil*, con trescientas frases cada uno. El difícil incluye
  cifras, símbolos, rutas y direcciones de correo.
- **Con tildes o sin ellas**: *Escribir con tildes* elige entre las mismas frases con acentos o sin
  ellos. Va desmarcado de serie, porque las tildes obligan a usar teclas muertas y bajan la
  precisión. La ñ se conserva siempre: es una letra con tecla propia, no una tilde.
- **Tres estilos**: *Teclado de juguete*, *Recreativa* (corres contra tu récord o, si aún no tienes,
  contra tu objetivo) y *Cuento de papel* (un camino que recorres al escribir). Cambian el aspecto,
  no las reglas ni las marcas.
- **Se escribe sobre la propia frase**, sin caja aparte: lo escrito cambia de color, con cursor en el
  carácter pendiente y un destello en el que has fallado.
- **Teclado en pantalla**: señala la tecla que toca, con su Mayús, su Alt Gr o su tilde. El cuento de
  papel no lo lleva: ahí va el camino.
- **Frases sin repetir**: salen como las cartas de una baraja. Ninguna se repite hasta que han
  salido las trescientas de su nivel y variante, y entonces empieza otra vuelta. Se recuerda entre
  partidas.
- **Solo frases pendientes**: con esta opción, cada frase que escribes sin ningún error queda
  completada y deja de salir; las falladas o saltadas siguen saliendo. Puedes permitir hasta cinco
  fallos por frase para darla por buena. Al completar una, lo avisa con un sello y el contador sube.
  Al completar las trescientas de un bloque, avisa y el bloque vuelve a empezar.
- **Sin trampas**: no se puede pegar texto ni seleccionar la frase.
- **Avisos mientras juegas**: si *Bloq Mayús* está activado o si las teclas no están llegando al
  juego, lo dice debajo de la frase.
- **Recuerda lo elegido**: modo, nivel, número de frases, duración, estilo, las dos opciones y los
  fallos permitidos se conservan de una apertura a otra.

### Ver cómo vas

- **En vivo**: palabras por minuto (ppm), tiempo y racha de aciertos seguidos.
- **Resultado al terminar**: ritmo, precisión, errores y mejor racha. Compara la partida con tu récord
  del mismo modo, nivel, variante de tildes y longitud (número de frases o duración), dice si has
  cumplido tu objetivo (o qué te ha faltado) y enseña las tres teclas que más has fallado.
- **Historial**: las últimas doscientas partidas con su fecha, modo, nivel, longitud, ppm, precisión,
  errores, frases y tiempo. Tu mejor partida de cada modo, nivel, variante de tildes y longitud se
  conserva aunque sea más antigua. Las que llegan a tu objetivo actual llevan una estrella.
- **Partidas incompletas**: las que cortas con *Terminar*, con Esc o cerrando la ventana, o
  aquellas en las que saltas más de la mitad de las frases, se guardan marcadas como incompletas y
  no cuentan para récords, medias ni objetivo.
- **Progresión**: el ritmo y la precisión partida a partida, en dos gráficas con la misma línea de
  tiempo, con la media de las cinco últimas y la tendencia. Al pasar el ratón, o con las flechas, se
  ven las cifras de cada partida. Debajo va un desglose de medias y mejores marcas por modo, nivel y
  tildes. Se puede filtrar por las tres cosas, porque el ritmo en *Fácil* sin tildes y en *Difícil*
  con ellas no son comparables.
- **Objetivo**: fija un ritmo y una precisión a alcanzar. Se pinta como una línea en cada gráfica y
  se cuenta cuántas de tus diez últimas partidas llegan a las dos cifras a la vez.
- **Teclas flojas**: las teclas con más tasa de fallo de tus partidas. Mayúsculas y minúsculas
  cuentan como la misma tecla; las vocales con tilde van aparte, porque en ellas el fallo suele
  estar en la tecla muerta.
- **Frases completadas**: cuántas llevas de cada nivel y variante con *Solo frases pendientes*.

### Ayuda a mano

- Al pulsar la versión, abajo a la izquierda en el inicio, se abre este README dentro del juego. Los
  enlaces a páginas web se abren en tu navegador.

## Requisitos

- Windows 10 u 11.
- **Microsoft Edge WebView2**, el componente de Windows con el que se pinta la ventana. Viene con
  Windows 11 y con casi todos los Windows 10; si falta, el juego avisa y dice
  [de dónde bajarlo](https://developer.microsoft.com/microsoft-edge/webview2), gratis.
- Una ventana de **860 x 500** o mayor, contando el escalado de Windows. El juego se agranda o encoge
  entero con ella.
- Teclado en **español**, para la ñ y las tildes.
- Para ejecutarlo desde el código: **Python 3.13**.

## Uso

1. Elige el **modo**, con su número de frases o su duración, y el **nivel**.
2. Marca **Escribir con tildes** si quieres las frases con acentos, y **Solo frases pendientes**
   si solo quieres las que aún no has completado. En **Fallos permitidos por frase** decides cuántos
   errores admite una para darse por completada.
3. Elige el **estilo** que más te guste, abajo a la derecha.
4. Pulsa **Jugar** (o Intro, o F5). Tras una cuenta atrás, empieza.
5. Escribe la frase. Solo la tecla correcta avanza.
6. Si una frase se te atraganta, pulsa Tab para saltarla. No cuenta como completada.
7. Pulsa **Terminar** (o Esc) para acabar antes de tiempo.
8. Mira el resultado y pulsa **Otra partida** para repetir con lo mismo, o **Cambiar modo** para
   volver al inicio. Desde allí se abren el **Historial** y la **Progresión**.

### Atajos de teclado

| Tecla | Qué hace |
|---|---|
| F5 o Intro | Empezar una partida |
| Esc | Terminar la partida en curso, o volver al inicio |
| Tab | Saltar la frase actual |
| Flechas | Recorrer las partidas en las gráficas de la progresión |

### El historial

- La **✕** de cada fila borra esa partida, después de pedir confirmación.
- Para empezar de cero, borra a mano `historial_partidas.json` (ver
  [Privacidad y datos](#privacidad-y-datos)).

## Privacidad y datos

La Tecla Justa no se conecta a internet. Todo lo que guarda va en la misma carpeta que el
programa (junto a `main.py` o al `.exe`):

- `historial_partidas.json`: tus últimas doscientas partidas, con el recuento de pulsaciones y
  fallos por tecla. Se guarda de forma segura: si se corta la luz a mitad de escritura, el
  historial anterior queda intacto. Si el fichero llega estropeado, se aparta como
  `historial_partidas.json.bak` (con un número si ya había otro) y el juego avisa al abrir, en vez
  de sobrescribirlo.
- `ajustes.json`: tu objetivo, tu estilo, lo último que elegiste, las frases que ya han salido y las que has
  completado. Si lo borras, se pierde todo eso y las frases vuelven a empezar. Si llega estropeado,
  se aparta como `ajustes.json.bak` y el juego avisa al abrir, igual que con el historial.
- `info.log`: registro de actividad (aperturas, cierres, partidas y errores), para averiguar
  qué ha pasado si algo falla.

## Limitaciones conocidas

- Con **dos monitores de escalado distinto**, en el secundario el texto puede verse algo borroso:
  el juego usa el escalado del principal.
- **Pensado para teclado español.** Con otra distribución puede que no haya forma de escribir la
  ñ o algún símbolo: como no hay retroceso, la frase se queda parada en ese carácter hasta que la
  saltes con Tab.
- **Los datos van junto al programa**, así que tiene que estar en una carpeta donde se pueda
  escribir (no en *Archivos de programa*). Si no se puede, el juego avisa al abrir y funciona sin
  guardar nada.
- **Una sola ventana por carpeta**: abrir el juego otra vez trae al frente el que ya está abierto.
- `info.log` crece con cada partida y no se recorta solo; se puede borrar sin problema.
- La interfaz está solo en español.
- Solo se ha probado en Windows 11.

## Ejecutarlo desde el código

```powershell
git clone https://github.com/spaizor/la-tecla-justa.git
cd la-tecla-justa
py -3.13 -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python main.py
```

Para jugar solo hace falta `pywebview`; el resto de `requirements.txt` es lo que `pywebview` necesita
y lo que se usa para las pruebas y para compilar el `.exe`. Las pruebas se lanzan así:

```powershell
.venv\Scripts\python -m pytest tests/
```

Con `python -m pytest` a propósito: es lo que pone la carpeta del proyecto en la ruta de importación.

### Compilar el .exe

```powershell
.venv\Scripts\pyinstaller build.spec
```

Deja la carpeta `dist\La Tecla Justa`, con `La Tecla Justa.exe` dentro, que funciona sin tener
Python instalado.

## Cómo funciona por dentro

La ventana es una página (HTML, CSS y JavaScript, sin librerías) dentro de `pywebview`, que la enseña
con el WebView2 de Windows. La página se abre como fichero, sin servidor, y tiene prohibido pedir nada
de fuera: hasta las letras van incluidas. Las reglas, los ficheros y las cuentas son de Python: la
página le manda las teclas pulsadas en cada frase y Python las repasa antes de guardar nada.

Toda una partida cabe en dos contadores, pulsaciones y errores, porque lo escrito es siempre un trozo
correcto de la frase: la precisión es su cociente y las ppm salen de las pulsaciones correctas, con
la convención estándar de 5 pulsaciones por palabra.

| Fichero | Qué hace |
|---|---|
| `main.py` | Arranque: abre la ventana y apunta la apertura y el cierre en el log |
| `app/ventana.py` | La ventana, su tamaño y el cierre sin perder la partida |
| `app/api.py` | Lo que la página le pide a Python: jugar, guardar y consultar |
| `app/informes.py` | Lo que enseñan el historial, la progresión y este README |
| `core/partida.py` | Una partida: qué frases salen, el recuento y el resultado |
| `core/frases.py` | Las frases del juego: con y sin tildes, en tres niveles |
| `core/metricas.py` | Recuento de pulsaciones y errores, precisión y ppm |
| `core/historial.py` | Lectura y escritura del historial de partidas |
| `core/estadisticas.py` | Medias, series, tendencia, récord, objetivo y teclas flojas |
| `core/ajustes.py` | Lectura y escritura de `ajustes.json` |
| `core/sorteo.py` | Sorteo de frases sin repetir hasta acabar la vuelta |
| `core/ficheros.py` | Guardado seguro de los JSON |
| `web/` | La página: pantallas, mecánica de tecleo, gráficas, los tres estilos y las letras |
| `utils/` | Rutas (válidas también dentro del `.exe`), log, nombre y versión, consultas a Windows y lectura e interpretación de este README |
| `tests/` | Pruebas automáticas de `core/`, de `app/` y de parte de `utils/` |
| `build.spec` | Receta de PyInstaller para compilar el `.exe` |

## Historial de versiones

- **2.1** (01-01-2027): con Solo frases pendientes se puede elegir cuantos fallos se permiten por frase, de 0 a 5, para darla por completada. Al completar una sale un sello sobre la siguiente y el contador sube, y el resultado dice cuantas has completado en la partida.
- **2.0** (01-01-2027): ventana nueva, hecha de cero, con tres estilos a elegir: teclado de juguete, recreativa y cuento de papel. Teclado en pantalla con la tecla que toca, racha de aciertos y carrera contra tu record. Todo el juego se agranda o encoge con la ventana. El historial ensena todas las partidas guardadas. El ritmo y la precision van en dos graficas, con las cifras de cada partida. El README se ve con formato dentro del juego. Se conservan las partidas, los records y los ajustes de antes. Necesita Microsoft Edge WebView2, que viene con Windows 11.
- **1.1** (26-12-2026): las partidas que llegan al objetivo salen en amarillo en la tabla del historial. Records separados por numero de frases o duracion. En el modo frases hay que escribir al menos la mitad de las elegidas para que la partida cuente. Unos ajustes estropeados se apartan y se avisa, sin perder las frases completadas. Tab salta una sola frase aunque se deje pulsado. Al acabarse las frases pendientes ya no se olvidan las demas que habian salido. Corregida una tilde en una frase. README en ingles.
- **1.0** (13-12-2026): primera version con descarga del .exe. Con la partida en marcha se apagan los botones del historial y la etiqueta de version.
- **0.8** (29-11-2026): se recuerdan modo, nivel, frases, duracion y casillas entre aperturas. Filtro de tildes en la progresion, con el desglose separado. Avisos de Bloq Mayus y de que las teclas no llegan al juego. Solo se puede abrir una ventana por carpeta. Cerrar a mitad de partida la guarda como incompleta. Una tecla muerta con una letra que no la admite cuenta como fallo. Escape cierra las ventanas emergentes y el .exe ocupa menos.
- **0.7** (29-11-2026): las ventanas caben en pantallas de 1280x720 y, en las mas pequenas, se reduce todo para que quepa. Compatible con el escalado de Windows, para que el texto no se vea borroso. La ventana principal se compacta si es baja. Tildes en toda la interfaz.
- **0.6** (29-11-2026): trescientas frases por nivel y fuera los caracteres que no tienen tecla propia. Las partidas cortadas o con todas las frases saltadas se guardan marcadas y no cuentan para records, medias ni objetivo. Los records ya no se pierden al pasar de doscientas partidas. Un historial o unos ajustes estropeados, o una carpeta sin permiso de escritura, ya no impiden abrir el juego. Icono en las ventanas.
- **0.5** (28-11-2026): primera version publica, con todo lo de las versiones previas. El juego pasa a llamarse La Tecla Justa.

### Antes de publicarse

Desarrollo privado previo al repositorio publico.

- **Previa** (22-11-2026): casilla Solo frases pendientes: las frases escritas sin ningun error dejan de salir. Panel Frases completadas en la ventana de progresion.
- **Previa** (04-10-2026): recuento de fallos por tecla, tabla de teclas flojas y las tres teclas mas falladas al terminar. Objetivo de ritmo y precision y aviso de record. Las frases dejan de repetirse hasta acabar la vuelta.
- **Previa** (05-09-2026): el historial se guarda de forma segura y, si llega estropeado, se aparta y se avisa. La duracion del contrarreloj ya no se puede cambiar a mitad de partida. La grafica pinta ritmo y precision a la vez. Se escribe sobre la propia frase, sin caja aparte.
- **Previa** (29-08-2026): ventana de progresion con grafica, media movil, tendencia y desglose por modo y nivel. El historial guarda doscientas partidas. Limpiar tabla deja de borrar el fichero.
- **Previa** (26-08-2026): nivel y duracion en la tabla del historial, boton Borrar partida y cien frases por nivel.
- **Previa** (17-08-2026): cuenta atras grande y en color, crono que avisa en los ultimos segundos del contrarreloj y columna de frases completadas.
- **Previa** (15-08-2026): registro de actividad en info.log.
- **Previa** (14-08-2026): primera version: modo frases y contrarreloj, tres niveles, frases con y sin tildes, la tecla equivocada no escribe, pegado bloqueado e historial local.

## Licencia

[MIT](LICENSE): puedes usarlo, copiarlo, cambiarlo y repartirlo libremente, manteniendo el aviso
de la licencia.

Las letras de `web/fuentes/` son de sus autores (Fredoka, Grandstander, Jersey 15, Nunito y VT323) y
van con la SIL Open Font License, que acompaña a cada una.
