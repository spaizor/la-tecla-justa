# La Tecla Justa

*[English version](README.en.md)*

**Juego de mecanografía para Windows.** Practica velocidad y precisión escribiendo frases en
español. Aquí solo escribe la tecla justa: si te equivocas, el fallo se apunta, el carácter
destella en rojo y el cursor no avanza hasta que aciertes. No hay retroceso, así que un error
cometido ya no se puede borrar y la precisión mide lo que de verdad has tecleado.

- Sin instalador: se descomprime y se abre, sin necesidad de tener Python.
- Frases con tildes o sin ellas, en tres niveles.
- Gráfica de progreso, objetivo personal y teclas que más fallas.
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

![Ventana principal en mitad de una partida](capturas/partida.png)

![Ventana de progresión con la gráfica, el objetivo y las teclas flojas](capturas/progresion.png)

Las partidas que se ven son datos de ejemplo.

## Características

### Jugar

- **Modo frases**: escribe 1, 3, 5 o 10 frases seguidas. La partida termina al completar la
  última.
- **Modo contrarreloj**: frases encadenadas durante 30, 60 o 120 segundos. El tiempo arranca con
  la primera pulsación.
- **Tres niveles**: *Fácil*, *Normal* y *Difícil*, con trescientas frases cada uno. El difícil incluye
  cifras, símbolos, rutas y direcciones de correo.
- **Con tildes o sin ellas**: la casilla *Escribir con tildes* elige entre las mismas frases con
  acentos o sin ellos. Va desmarcada de serie, porque las tildes obligan a usar teclas muertas y
  bajan la precisión. La ñ se conserva siempre: es una letra con tecla propia, no una tilde.
- **Se escribe sobre la propia frase**, sin caja aparte: en verde hasta donde has llegado, con
  cursor en el carácter pendiente y un destello rojo en el que has fallado.
- **Frases sin repetir**: salen como las cartas de una baraja. Ninguna se repite hasta que han
  salido las trescientas de su nivel y variante, y entonces empieza otra vuelta. Se recuerda entre
  partidas.
- **Solo frases pendientes**: con esta casilla marcada, cada frase que escribes sin ningún error
  queda completada y deja de salir; las falladas o saltadas siguen saliendo. Al completar las
  trescientas de un bloque, avisa y el bloque vuelve a empezar.
- **Sin trampas**: no se puede pegar texto ni seleccionar la frase.
- **Avisos mientras juegas**: si *Bloq Mayús* está activado o si las teclas no están llegando al
  juego, lo dice debajo de la frase.
- **Recuerda lo elegido**: modo, nivel, número de frases, duración y las dos casillas se conservan
  de una apertura a otra.

### Ver cómo vas

- **Métricas en vivo**: palabras por minuto (ppm), precisión, errores y pulsaciones totales.
- **Resumen al terminar**: avisa si la partida es un récord entre las de su mismo modo, nivel,
  variante de tildes y longitud (número de frases o duración), dice si has cumplido tu objetivo
  (o qué te ha faltado) y lista las tres teclas que más has fallado.
- **Historial**: guarda las últimas doscientas partidas con su fecha, modo, nivel, ppm,
  precisión, errores, frases y duración. La tabla muestra las veinte últimas. Tu mejor partida
  de cada modo, nivel, variante de tildes y longitud se conserva aunque sea más antigua.
  Las que llegan a tu objetivo actual salen en amarillo.
- **Partidas incompletas**: las que cortas con *Finalizar*, con Esc o cerrando la ventana, o
  aquellas en las que saltas más de la mitad de las frases, se guardan marcadas con un asterisco y
  no cuentan para récords, medias ni objetivo.
- **Ventana de progresión**: grafica el ritmo y la precisión partida a partida, cada uno con su
  escala, con la media de las cinco últimas, la tendencia y un desglose de medias y mejores
  marcas por modo, nivel y tildes. Se puede filtrar por las tres cosas, porque el ritmo en *Fácil*
  sin tildes y en *Difícil* con ellas no son comparables.
- **Objetivo**: fija un ritmo y una precisión a alcanzar. Se pinta como una línea en la gráfica y
  se cuenta cuántas de tus diez últimas partidas llegan a las dos cifras a la vez.
- **Teclas flojas**: las teclas con más tasa de fallo de tus partidas. Mayúsculas y minúsculas
  cuentan como la misma tecla; las vocales con tilde van aparte, porque en ellas el fallo suele
  estar en la tecla muerta.
- **Frases completadas**: cuántas llevas de cada nivel y variante con la casilla *Solo frases
  pendientes*.

### Ayuda a mano

- Al pulsar la versión, arriba a la derecha, se abre este README dentro del juego.

## Requisitos

- Windows 10 u 11.
- Una pantalla de **1280 x 720** o mayor, contando el escalado de Windows: un portátil de
  1920 x 1080 al 150 % equivale justo a eso. La ventana se ajusta a la pantalla al abrirse, y si es más
  pequeña se reduce todo para que quepa.
- Teclado en **español**, para la ñ y las tildes.
- Para ejecutarlo desde el código: **Python 3.13** (con Tkinter, que viene en el instalador de
  python.org).

## Uso

1. Elige el **modo**, el **nivel** y, según el modo, el número de frases o la duración.
2. Marca **Escribir con tildes** si quieres las frases con acentos, y **Solo frases pendientes**
   si solo quieres las que aún no has escrito sin errores.
3. Pulsa **Iniciar partida** (o F5). Tras una cuenta atrás de tres segundos, empieza.
4. Escribe la frase. Solo la tecla correcta avanza.
5. Si una frase se te atraganta, pulsa Tab para saltarla. No cuenta como completada.
6. Pulsa **Finalizar** (o Esc) para terminar antes de tiempo.
7. Mira el resultado en las tarjetas de métricas y en la tabla del historial, y pulsa **Ver
   progresión** para ver la evolución de todas tus partidas.

### Atajos de teclado

| Tecla | Qué hace |
|---|---|
| F5 | Iniciar partida |
| Esc | Terminar la partida en curso, o cerrar la ventana de progresión o la del README |
| Tab | Saltar la frase actual |

### El historial

- **Limpiar tabla** solo despeja lo que se ve; el mismo botón lo vuelve a mostrar, y las
  partidas vuelven también al terminar la siguiente o al reabrir el juego. Las partidas siguen
  guardadas.
- **Borrar partida** sí quita del historial la fila marcada, después de pedir confirmación.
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
- `ajustes.json`: tu objetivo, lo último que elegiste, las frases que ya han salido y las que has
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
.venv\Scripts\python main.py
```

El juego no necesita instalar nada más. Las dependencias de `requirements.txt` solo hacen falta
para las pruebas y para compilar el `.exe`:

```powershell
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python -m pytest tests/
```

Las pruebas se lanzan con `python -m pytest` a propósito: es lo que pone la carpeta del proyecto
en la ruta de importación.

### Compilar el .exe

```powershell
.venv\Scripts\pyinstaller build.spec
```

Deja la carpeta `dist\La Tecla Justa`, con `La Tecla Justa.exe` dentro, que funciona sin tener
Python instalado.

## Cómo funciona por dentro

Es una ventana de Tkinter, sin librerías externas: la gráfica de progresión está dibujada a mano
en un `Canvas`. Toda una partida cabe en dos contadores, pulsaciones y errores, porque lo
escrito es siempre un trozo correcto de la frase: la precisión es su cociente y las ppm salen
de las pulsaciones correctas, con la convención estándar de 5 pulsaciones por palabra.

| Fichero | Qué hace |
|---|---|
| `main.py` | Arranque: abre la ventana y apunta la apertura y el cierre en el log |
| `core/frases.py` | Las frases del juego: con y sin tildes, en tres niveles |
| `core/metricas.py` | Recuento de pulsaciones y errores, precisión y ppm |
| `core/historial.py` | Lectura y escritura del historial de partidas |
| `core/estadisticas.py` | Medias, series, tendencia, récord, objetivo y teclas flojas |
| `core/ajustes.py` | Lectura y escritura de `ajustes.json` |
| `core/sorteo.py` | Sorteo de frases sin repetir hasta acabar la vuelta |
| `core/ficheros.py` | Guardado seguro de los JSON |
| `ui/app.py` | Ventana principal, modos de juego y mecánica de tecleo |
| `ui/progreso.py` | Ventana de progresión: gráfica y desglose |
| `ui/theme.py` | Colores, tipografías y estilos |
| `ui/ventana.py` | Escalado de Windows y tamaño de las ventanas |
| `utils/` | Rutas (válidas también dentro del `.exe`), log, versión, consultas a Windows y lectura de este README |
| `tests/` | Pruebas automáticas de todo `core/`, de las cuentas de `ui/ventana.py` y de parte de `utils/` |
| `build.spec` | Receta de PyInstaller para compilar el `.exe` |

## Historial de versiones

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
