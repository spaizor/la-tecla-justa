"""Pruebas unitarias del recuento de pulsaciones y de las frases del juego."""

import json
import random
import string
import tempfile
import unicodedata
import unittest
from pathlib import Path

from core.frases import PHRASE_LEVELS, PHRASE_VARIANTS, PHRASES, phrase_variant, phrases_for
from core.ajustes import read_settings
from core.ficheros import quarantine_file
from core.historial import (
    UnreadableHistory,
    complete_records,
    history_ppm,
    load_history,
    read_history,
    record_from_result,
    save_history,
    record_length,
    trim_history,
)
from core.metricas import (
    WORDS_PER_UNIT,
    SessionResult,
    SessionTally,
    accuracy_percent,
    is_typing_char,
    key_for,
    resolve_keystroke,
    session_is_complete,
    words_per_minute,
)

# La enye queda fuera a proposito: no es una tilde, es una letra del alfabeto
# espanol, y ademas tiene tecla propia, asi que no obliga a componer nada.
ACENTOS = set("áéíóúüÁÉÍÓÚÜ")
# Lo que tiene tecla en el teclado espanol de Windows, sin las teclas muertas
# sueltas (^ ` ~), que obligan a componer. Las vocales con tilde si se componen.
TECLAS_ESPANOL = set(
    string.ascii_letters
    + string.digits
    + " ñÑçÇáéíóúüÁÉÍÓÚÜ"
    + "ºª\\!|\"@·#$%€&¬/()='?¿¡[]*+{}<>,;.:-_"
)
ESCUDO = ""  # zona de uso privado: no aparece en ningun texto real


def sin_acentos(texto: str) -> str:
    """Quita las tildes de las vocales pero respeta la enye."""
    protegido = texto.replace("ñ", ESCUDO).replace("Ñ", ESCUDO + ESCUDO)
    plano = "".join(
        letra
        for letra in unicodedata.normalize("NFD", protegido)
        if unicodedata.category(letra) != "Mn"
    )
    return plano.replace(ESCUDO + ESCUDO, "Ñ").replace(ESCUDO, "ñ")


def teclear(frase: str, teclas: str) -> tuple[SessionTally, str]:
    """Simula pulsaciones sobre una frase con la mecanica del juego.

    Reproduce el bucle de `_on_key_press` sin la ventana: se descarta lo que no
    es un caracter y solo la tecla acertada se escribe y avanza la posicion.
    """
    tally = SessionTally()
    escrito = ""
    for tecla in teclas:
        if not is_typing_char(tecla):
            continue
        if tally.register(frase, len(escrito), tecla):
            escrito += tecla
    return tally, escrito


class TeclasQueCuentanTests(unittest.TestCase):
    """Valida que solo se contabilicen las teclas de caracter."""

    def test_letras_numeros_y_signos_cuentan(self):
        """Todo lo que produce texto visible es una pulsacion."""
        for caracter in "aZ9 .,;:@#/-_\"'()[]{}":
            with self.subTest(caracter=caracter):
                self.assertTrue(is_typing_char(caracter))

    def test_la_barra_invertida_y_la_arroba_cuentan(self):
        """Regresión: se filtra por caracter, no por modificadores.

        En Windows AltGr llega con Control y Alt marcados, asi que mirar el
        estado de las teclas dejaria fuera justo estos caracteres.
        """
        self.assertTrue(is_typing_char("\\"))
        self.assertTrue(is_typing_char("@"))

    def test_teclas_de_control_y_atajos_no_cuentan(self):
        """Retroceso, intro, tabulador, escape y Ctrl+algo no penalizan."""
        for caracter in ("", "\b", "\r", "\n", "\t", "\x1b", "\x01", "\x16"):
            with self.subTest(caracter=repr(caracter)):
                self.assertFalse(is_typing_char(caracter))

    def test_una_tecla_muerta_que_no_encaja_cuenta_como_un_fallo(self):
        """`´` y `x` llegan juntos en un evento: es un error, y solo uno."""
        self.assertTrue(is_typing_char("´x"))
        self.assertFalse(is_typing_char("´\b"))
        tally = SessionTally()
        for caracter in ("x", "´"):
            with self.subTest(pendiente=caracter):
                self.assertFalse(tally.register(caracter, 0, "´x"))
        self.assertEqual((tally.keystrokes, tally.errors), (1, 1))
        self.assertTrue(tally.register("x", 0, "x"))


class ResolverPulsacionTests(unittest.TestCase):
    """Valida la comprobacion de la tecla contra el caracter pendiente."""

    def test_acierta_el_caracter_de_su_posicion(self):
        """La tecla correcta en la posicion correcta acierta."""
        self.assertTrue(resolve_keystroke("hola", 0, "h"))
        self.assertTrue(resolve_keystroke("hola", 3, "a"))

    def test_falla_con_otro_caracter(self):
        """Cualquier otra tecla falla, incluida la misma en otra posicion."""
        self.assertFalse(resolve_keystroke("hola", 0, "x"))
        self.assertFalse(resolve_keystroke("hola", 0, "H"))
        self.assertFalse(resolve_keystroke("hola", 1, "h"))

    def test_mas_alla_del_final_siempre_falla(self):
        """No se puede escribir mas alla de la frase."""
        self.assertFalse(resolve_keystroke("hola", 4, "a"))
        self.assertFalse(resolve_keystroke("", 0, "a"))


class RecuentoDeSesionTests(unittest.TestCase):
    """Valida el recuento acumulado de una sesion."""

    def test_frase_perfecta(self):
        """Sin fallos, pulsaciones y aciertos coinciden."""
        tally, escrito = teclear("hola", "hola")
        self.assertEqual(escrito, "hola")
        self.assertEqual((tally.keystrokes, tally.errors, tally.correct_chars), (4, 0, 4))

    def test_los_errores_no_se_pueden_borrar(self):
        """Regresión: completar la frase ya no garantiza el 100%.

        Antes se medía el texto final, asi que corregir un fallo lo hacía
        desaparecer del recuento y el modo frases daba siempre 100.0%.
        """
        tally, escrito = teclear("hola", "hxola")
        self.assertEqual(escrito, "hola", "la frase se entrega completa y correcta")
        self.assertEqual(tally.keystrokes, 5)
        self.assertEqual(tally.errors, 1)
        self.assertAlmostEqual(accuracy_percent(tally.keystrokes, tally.correct_chars), 80.0)

    def test_muchos_fallos_repartidos(self):
        """Un fallo cada cuatro caracteres deja la precision en su sitio."""
        frase = "Una buena tecnica reduce el cansancio y aumenta la confianza."
        teclas = "".join(
            ("@" if indice % 4 == 3 else "") + caracter
            for indice, caracter in enumerate(frase)
        )
        tally, escrito = teclear(frase, teclas)
        self.assertEqual(escrito, frase)
        self.assertEqual(tally.errors, 15)
        self.assertEqual(tally.keystrokes, len(frase) + 15)
        self.assertAlmostEqual(
            accuracy_percent(tally.keystrokes, tally.correct_chars), 80.3, places=1
        )

    def test_la_tecla_equivocada_repetida_cuenta_una_vez(self):
        """Dejar apoyada una tecla mala no dispara errores en rafaga."""
        tally, escrito = teclear("hola", "hxxxxxola")
        self.assertEqual(escrito, "hola")
        self.assertEqual(tally.errors, 1)
        self.assertEqual(tally.keystrokes, 5)

    def test_un_fallo_distinto_por_medio_vuelve_a_contar(self):
        """Solo se agrupan las repeticiones seguidas de la misma tecla."""
        _, escrito = teclear("hola", "hxyxola")
        self.assertEqual(escrito, "hola")
        tally, _ = teclear("hola", "hxyxola")
        self.assertEqual(tally.errors, 3)

    def test_acertar_reinicia_la_agrupacion(self):
        """Tras acertar, la misma tecla mala vuelve a ser un error nuevo."""
        tally, _ = teclear("hola", "hxoxla")
        self.assertEqual(tally.errors, 2)

    def test_las_teclas_sin_caracter_no_penalizan(self):
        """Retroceso e intro se ignoran, no restan ni suman."""
        tally, escrito = teclear("hola", "h\b\r\nola")
        self.assertEqual(escrito, "hola")
        self.assertEqual((tally.keystrokes, tally.errors), (4, 0))

    def test_lo_escrito_es_siempre_un_prefijo_correcto(self):
        """El descuadre es imposible: nunca se cuela un caracter erroneo."""
        frase = "Escribe con calma al principio y la rapidez llegara despues."
        aleatorio = random.Random(20260812)
        teclas = "".join(
            aleatorio.choice(string.ascii_letters + " .")
            if aleatorio.random() < 0.6
            else frase[indice % len(frase)]
            for indice in range(4000)
        )
        tally, escrito = teclear(frase, teclas)
        self.assertTrue(frase.startswith(escrito), f"texto descuadrado: {escrito!r}")
        self.assertEqual(tally.correct_chars, len(escrito))

    def test_aciertos_mas_errores_igual_a_pulsaciones(self):
        """Invariante del recuento en cualquier escenario."""
        casos = ["hola", "hxola", "xxxx", "", "hxyzola", "h\bola"]
        for teclas in casos:
            with self.subTest(teclas=teclas):
                tally, _ = teclear("hola", teclas)
                self.assertEqual(tally.correct_chars + tally.errors, tally.keystrokes)

    def test_las_frases_completadas_se_cuentan_aparte(self):
        """Saltar una frase no la da por completada."""
        tally = SessionTally()
        self.assertEqual(tally.completed_phrases, 0)
        tally.completed_phrases += 1
        tally.start_phrase()
        self.assertEqual(tally.completed_phrases, 1)
        self.assertEqual(tally.last_wrong, "")

    def test_los_fallos_de_la_frase_se_cuentan_aparte_y_se_reinician(self):
        """`phrase_errors` es de la frase en curso; `errors`, de toda la sesion."""
        tally, _ = teclear("hola", "hxxola")
        self.assertEqual(tally.phrase_errors, 1)
        tally.start_phrase()
        self.assertEqual(tally.phrase_errors, 0)
        self.assertEqual(tally.errors, 1)
        limpia, _ = teclear("hola", "hola")
        self.assertEqual(limpia.phrase_errors, 0)


class RecuentoPorTeclaTests(unittest.TestCase):
    """Valida que se apunte que tecla se fallo, no solo cuantas."""

    def test_el_fallo_se_apunta_a_la_tecla_que_tocaba(self):
        """Se apunta el caracter de la frase, no el que se pulso."""
        tally, _ = teclear("hola", "hxola")
        self.assertEqual(tally.key_misses, {"o": 1})
        self.assertNotIn("x", tally.key_presses)

    def test_las_pulsaciones_por_tecla_incluyen_las_falladas(self):
        """Son las pulsaciones dirigidas a la tecla: aciertos mas fallos."""
        tally, _ = teclear("hola", "hxyola")
        self.assertEqual(tally.key_presses, {"h": 1, "o": 3, "l": 1, "a": 1})
        self.assertEqual(tally.key_misses, {"o": 2})

    def test_la_autorrepeticion_tampoco_infla_la_tecla(self):
        """Una tecla mala apoyada cuenta una vez, igual que en el total."""
        tally, _ = teclear("hola", "hxxxxxola")
        self.assertEqual(tally.key_misses, {"o": 1})
        self.assertEqual(tally.key_presses["o"], 2)

    def test_el_recuento_por_tecla_suma_lo_mismo_que_la_sesion(self):
        """La suma de las teclas da las pulsaciones y los errores totales.

        Al completar la frase se vuelve a empezar, como hace el juego al pasar a
        la siguiente: mas alla del final no hay tecla a la que apuntar nada.
        """
        frase = "Escribe con calma al principio y la rapidez llegara despues."
        aleatorio = random.Random(20261004)
        tally = SessionTally()
        posicion = 0
        for _ in range(3000):
            if aleatorio.random() < 0.4:
                tecla = aleatorio.choice(string.ascii_letters + " .")
            else:
                tecla = frase[posicion]
            if tally.register(frase, posicion, tecla):
                posicion += 1
                if posicion == len(frase):
                    posicion = 0
                    tally.start_phrase()
        self.assertGreater(tally.errors, 0)
        self.assertEqual(sum(tally.key_presses.values()), tally.keystrokes)
        self.assertEqual(sum(tally.key_misses.values()), tally.errors)

    def test_mayusculas_y_minusculas_son_la_misma_tecla(self):
        """Fallar la `A` suele ser fallar el Shift: es la tecla de la `a`."""
        tally, _ = teclear("Aa", "aAa")
        self.assertEqual(tally.key_presses, {"a": 3})
        self.assertEqual(tally.key_misses, {"a": 1})

    def test_las_tildes_van_aparte_de_su_vocal(self):
        """En la vocal con tilde el fallo esta en la tecla muerta."""
        self.assertEqual(key_for("Á"), "á")
        self.assertNotEqual(key_for("á"), key_for("a"))
        self.assertEqual(key_for("Ñ"), "ñ")

    def test_el_registro_guardado_lleva_el_recuento(self):
        """La partida se guarda con las dos tablas por tecla."""
        result = SessionResult(
            mode="Frases",
            level="Normal",
            accents=False,
            duration_seconds=10.0,
            keystrokes=6,
            correct_chars=4,
            errors=2,
            accuracy=66.7,
            ppm=4.8,
            completed_phrases=1,
            timestamp="04-10-2026 10:00",
            key_presses={"o": 3, "h": 1, "l": 1, "a": 1},
            key_misses={"o": 2},
        )
        record = record_from_result(result)
        self.assertEqual(record["key_presses"], {"a": 1, "h": 1, "l": 1, "o": 3})
        self.assertEqual(record["key_misses"], {"o": 2})


class PorcentajesTests(unittest.TestCase):
    """Valida las metricas derivadas del recuento."""

    def test_precision_sin_teclear_es_cien(self):
        """Antes de escribir nada la precision se muestra completa."""
        self.assertEqual(accuracy_percent(0, 0), 100.0)

    def test_precision_a_la_mitad(self):
        """La precision es la proporcion de aciertos sobre las pulsaciones."""
        self.assertAlmostEqual(accuracy_percent(200, 100), 50.0)

    def test_precision_nunca_supera_el_cien_por_cien(self):
        """Los aciertos jamas pueden pasar de las pulsaciones."""
        tally, _ = teclear("hola mundo", "hxola mundo")
        self.assertLessEqual(accuracy_percent(tally.keystrokes, tally.correct_chars), 100.0)


class PalabrasPorMinutoTests(unittest.TestCase):
    """Valida la conversion de pulsaciones correctas a ppm."""

    def test_convencion_de_cinco_pulsaciones_por_palabra(self):
        """250 aciertos en un minuto son 50 ppm con la convencion estandar."""
        self.assertAlmostEqual(words_per_minute(250, 60.0), 250 / WORDS_PER_UNIT)
        self.assertAlmostEqual(words_per_minute(250, 60.0), 50.0)

    def test_medio_minuto_duplica_el_ritmo(self):
        """El mismo texto en la mitad de tiempo da el doble de ppm."""
        self.assertAlmostEqual(words_per_minute(250, 30.0), 100.0)

    def test_sin_tiempo_o_sin_aciertos_el_ritmo_es_cero(self):
        """Evita divisiones por cero al cancelar una partida."""
        self.assertEqual(words_per_minute(100, 0.0), 0.0)
        self.assertEqual(words_per_minute(100, -5.0), 0.0)
        self.assertEqual(words_per_minute(0, 60.0), 0.0)

    def test_los_fallos_no_suman_ritmo(self):
        """El ppm mide lo entregado, no lo intentado."""
        tally, _ = teclear("hola", "hxxyola")
        self.assertAlmostEqual(words_per_minute(tally.correct_chars, 60.0), 4 / WORDS_PER_UNIT)


class HistorialTests(unittest.TestCase):
    """Valida la lectura defensiva de los registros guardados."""

    def test_lee_el_ppm_de_un_registro_correcto(self):
        """Un registro normal devuelve su valor numerico."""
        self.assertAlmostEqual(history_ppm({"ppm_value": 38.534}), 38.534)

    def test_registro_sin_ppm_o_corrupto_no_rompe(self):
        """Un historial editado a mano no debe tumbar el arranque."""
        self.assertEqual(history_ppm({}), 0.0)
        self.assertEqual(history_ppm({"ppm_value": None}), 0.0)
        self.assertEqual(history_ppm({"ppm_value": "rapido"}), 0.0)


class FicheroDelHistorialTests(unittest.TestCase):
    """Valida que el historial no se pierda al leerlo ni al guardarlo.

    Es el unico dato que guarda el juego y la siguiente partida lo reescribe
    entero, asi que las dos cosas que se prueban aqui son que un fichero
    estropeado se note y que el guardado no lo pueda dejar a medias. Estas
    pruebas si tocan disco, pero solo un directorio temporal propio.
    """

    def setUp(self):
        self._temp = tempfile.TemporaryDirectory()
        self.addCleanup(self._temp.cleanup)
        self.path = Path(self._temp.name) / "historial_partidas.json"

    def test_lo_guardado_se_vuelve_a_leer_igual(self):
        """El ciclo completo devuelve las mismas partidas."""
        records = [{"timestamp": "01-01-2026 10:00", "ppm_value": 42.0}]
        save_history(self.path, records)
        self.assertEqual(read_history(self.path), records)

    def test_el_guardado_no_deja_el_temporal_por_medio(self):
        """El fichero definitivo es el unico que queda en la carpeta."""
        save_history(self.path, [{"ppm_value": 1.0}])
        self.assertEqual([item.name for item in self.path.parent.iterdir()], [self.path.name])

    def test_un_historial_que_no_existe_es_un_historial_vacio(self):
        """La primera partida se juega sin fichero y eso es normal."""
        self.assertEqual(read_history(self.path), [])

    def test_un_historial_vacio_no_es_un_historial_roto(self):
        """Una lista vacia se lee como tal: no hay nada que avisar."""
        self.path.write_text("[]", encoding="utf-8")
        self.assertEqual(read_history(self.path), [])

    def test_un_json_ilegible_avisa_en_vez_de_pasar_por_vacio(self):
        """Confundirlo con un historial vacio es perder las partidas."""
        self.path.write_text("{esto no es json", encoding="utf-8")
        with self.assertRaises(UnreadableHistory):
            read_history(self.path)

    def test_un_json_que_no_es_una_lista_tambien_avisa(self):
        """El fichero es una lista de partidas: cualquier otra cosa esta rota."""
        self.path.write_text(json.dumps({"partidas": []}), encoding="utf-8")
        with self.assertRaises(UnreadableHistory):
            read_history(self.path)

    def test_la_lectura_defensiva_sigue_sin_tumbar_el_arranque(self):
        """`load_history` se traga el fallo: es la que usa quien no puede avisar."""
        self.path.write_text("{esto no es json", encoding="utf-8")
        self.assertEqual(load_history(self.path), [])

    def test_apartar_el_historial_conserva_lo_que_habia(self):
        """El fichero roto se renombra: no se borra ni se sobrescribe."""
        self.path.write_text("{esto no es json", encoding="utf-8")
        backup = quarantine_file(self.path)
        self.assertIsNotNone(backup)
        self.assertFalse(self.path.exists())
        self.assertEqual(backup.read_text(encoding="utf-8"), "{esto no es json")

    def test_apartar_otra_vez_no_pisa_la_copia_anterior(self):
        """La copia de la primera vez puede ser la unica que queda."""
        copias = []
        for texto in ("{uno", "{dos", "{tres"):
            self.path.write_text(texto, encoding="utf-8")
            copias.append(quarantine_file(self.path))
        self.assertEqual([copia.read_text(encoding="utf-8") for copia in copias], ["{uno", "{dos", "{tres"])
        self.assertEqual(
            [copia.name[len(self.path.name) :] for copia in copias],
            [".bak", ".bak2", ".bak3"],
        )

    def test_un_historial_con_bom_se_lee_igual(self):
        self.path.write_text('[{"mode": "Frases"}]', encoding="utf-8-sig")
        self.assertEqual(read_history(self.path), [{"mode": "Frases"}])

    def test_un_fichero_que_no_es_utf8_tampoco_tumba_el_arranque(self):
        """Los bytes raros fallan al decodificar, antes de llegar al JSON."""
        self.path.write_bytes('[{"mode": "Cami\xf3n"}]'.encode("latin-1"))
        with self.assertRaises(UnreadableHistory):
            read_history(self.path)
        self.assertEqual(read_settings(self.path), {})


class PartidasIncompletasTests(unittest.TestCase):
    """Una partida cortada se guarda, pero no cuenta para records ni medias."""

    def test_cortarla_antes_de_acabar_no_cuenta(self):
        self.assertFalse(session_is_complete(False, 3, 3, timed=False))
        self.assertFalse(session_is_complete(False, 3, 0, timed=True))

    def test_llegar_al_final_saltandolo_todo_tampoco(self):
        """Con Tab se llega al final del modo frases sin escribir ninguna."""
        self.assertFalse(session_is_complete(True, 0, 1, timed=False))
        self.assertTrue(session_is_complete(True, 1, 1, timed=False))

    def test_hace_falta_escribir_la_mitad_de_las_elegidas(self):
        for elegidas, minimo in ((1, 1), (3, 2), (5, 3), (10, 5)):
            with self.subTest(elegidas=elegidas):
                self.assertTrue(session_is_complete(True, minimo, elegidas, timed=False))
                self.assertFalse(session_is_complete(True, minimo - 1, elegidas, timed=False))

    def test_el_contrarreloj_agotado_cuenta_aunque_no_acabes_ninguna(self):
        self.assertTrue(session_is_complete(True, 0, 0, timed=True))

    def test_las_partidas_antiguas_cuentan_como_completas(self):
        antigua, cortada = {"ppm_value": 40.0}, {"ppm_value": 240.0, "completed": False}
        self.assertEqual(complete_records([cortada, antigua]), [antigua])


class LongitudDeLaPartidaTests(unittest.TestCase):
    def test_la_guardada_manda(self):
        self.assertEqual(record_length({"mode": "Frases", "length": 10, "completed_phrases": 6}), 10)

    def test_en_las_antiguas_se_deduce(self):
        for escritas, longitud in ((1, 1), (2, 3), (3, 3), (4, 5), (10, 10), (0, None), (11, None)):
            with self.subTest(escritas=escritas):
                self.assertEqual(record_length({"mode": "Frases", "completed_phrases": escritas}), longitud)
        for segundos, longitud in ((30.1, 30), (60.1, 60), (120.0, 120), (45.0, None)):
            with self.subTest(segundos=segundos):
                self.assertEqual(record_length({"mode": "Contrarreloj", "duration_seconds": segundos}), longitud)

    def test_un_registro_raro_no_rompe(self):
        for raro in ({}, {"length": "tres"}, {"length": True}, {"mode": "Contrarreloj", "duration_seconds": "x"}):
            with self.subTest(raro=raro):
                self.assertIsNone(record_length(raro))


class RecorteDelHistorialTests(unittest.TestCase):
    """El limite de partidas no puede llevarse por delante un record."""

    @staticmethod
    def _partida(ppm: float, level: str = "Normal", **extra) -> dict:
        return {"mode": "Frases", "level": level, "accents": False, "ppm_value": ppm, **extra}

    def test_por_debajo_del_limite_no_se_toca_nada(self):
        partidas = [self._partida(1.0), self._partida(2.0)]
        self.assertEqual(trim_history(partidas, limit=5), partidas)

    def test_sin_records_antiguos_se_van_las_ultimas(self):
        partidas = [self._partida(float(ppm)) for ppm in (9, 8, 7, 6, 5)]
        self.assertEqual(trim_history(partidas, limit=3), partidas[:3])

    def test_el_record_antiguo_se_conserva_al_final(self):
        partidas = [self._partida(40.0) for _ in range(5)] + [self._partida(90.0)]
        recortadas = trim_history(partidas, limit=3)
        self.assertEqual([history_ppm(item) for item in recortadas], [40.0, 40.0, 90.0])

    def test_cada_nivel_conserva_el_suyo(self):
        partidas = [self._partida(40.0)] * 5 + [self._partida(20.0, "Dificil"), self._partida(90.0)]
        recortadas = trim_history(partidas, limit=3)
        self.assertEqual([history_ppm(item) for item in recortadas], [40.0, 20.0, 90.0])

    def test_cada_longitud_conserva_el_suyo(self):
        partidas = [self._partida(40.0, length=3)] * 5 + [self._partida(30.0, length=10)]
        recortadas = trim_history(partidas, limit=3)
        self.assertEqual([history_ppm(item) for item in recortadas], [40.0, 40.0, 30.0])

    def test_una_partida_cortada_no_ocupa_el_sitio_del_record(self):
        partidas = [self._partida(40.0)] * 5 + [self._partida(240.0, completed=False)]
        recortadas = trim_history(partidas, limit=3)
        self.assertEqual([history_ppm(item) for item in recortadas], [40.0] * 3)


class VarianteDeTildesTests(unittest.TestCase):
    """Valida la traduccion de la casilla al bloque de frases."""

    def test_la_casilla_elige_el_bloque(self):
        """Marcada da las frases con tildes, sin marcar las planas."""
        self.assertEqual(phrase_variant(True), "con_tildes")
        self.assertEqual(phrase_variant(False), "sin_tildes")

    def test_los_dos_bloques_existen(self):
        """Los nombres usados son los que declara el modulo."""
        self.assertEqual(sorted(PHRASE_VARIANTS), ["con_tildes", "sin_tildes"])


class SeleccionDeFrasesTests(unittest.TestCase):
    """Valida el acceso que usa la interfaz para pedir frases."""

    def test_devuelve_el_nivel_y_la_variante_pedidos(self):
        """La casilla y el desplegable eligen bloque y nivel."""
        for nivel in PHRASE_LEVELS:
            with self.subTest(nivel=nivel):
                self.assertEqual(phrases_for(nivel, False), PHRASES["sin_tildes"][nivel])
                self.assertEqual(phrases_for(nivel, True), PHRASES["con_tildes"][nivel])

    def test_un_nivel_desconocido_cae_en_normal(self):
        """La interfaz solo ofrece los tres niveles, pero nadie se queda sin frase."""
        self.assertEqual(phrases_for("Imposible", False), PHRASES["sin_tildes"]["Normal"])


class FrasesDelJuegoTests(unittest.TestCase):
    """Comprueba el criterio del proyecto sobre las frases distribuidas."""

    def _todas(self, variante: str) -> list[str]:
        return [texto for nivel in PHRASE_LEVELS for texto in PHRASES[variante][nivel]]

    def test_las_dos_variantes_cubren_los_tres_niveles(self):
        """El modulo debe cubrir los niveles que ofrece la interfaz."""
        self.assertEqual(sorted(PHRASES), sorted(PHRASE_VARIANTS))
        for variante in PHRASE_VARIANTS:
            self.assertEqual(sorted(PHRASES[variante]), sorted(PHRASE_LEVELS))
            for nivel in PHRASE_LEVELS:
                with self.subTest(variante=variante, nivel=nivel):
                    self.assertGreaterEqual(len(PHRASES[variante][nivel]), 5)

        for nivel, otro in (("Facil", "Normal"), ("Dificil", "Normal"), ("Facil", "Dificil")):
            with self.subTest(niveles=(nivel, otro)):
                planas = PHRASES["sin_tildes"]
                self.assertFalse(set(planas[nivel]) & set(planas[otro]))

    def test_no_hay_frases_en_blanco_ni_repetidas(self):
        """Una frase vacia bloquearia la partida y una repetida no aporta."""
        for variante in PHRASE_VARIANTS:
            for nivel in PHRASE_LEVELS:
                textos = PHRASES[variante][nivel]
                with self.subTest(variante=variante, nivel=nivel):
                    self.assertTrue(all(texto.strip() for texto in textos))
                    self.assertEqual(len(set(textos)), len(textos))

    def test_la_variante_sin_tildes_no_lleva_ninguna(self):
        """Es el motivo de que exista: las tildes penalizan la precision."""
        for texto in self._todas("sin_tildes"):
            with self.subTest(texto=texto):
                self.assertFalse(ACENTOS & set(texto), f"frase con tildes: {texto}")

    def test_la_variante_sin_tildes_si_conserva_la_enye(self):
        """La enye no es una tilde, es una letra: quitarla seria una falta.

        Ademas tiene tecla propia en el teclado espanol, asi que no obliga a
        componer nada y no anade la dificultad que motiva el bloque plano.
        """
        planas = self._todas("sin_tildes")
        con_enye = [texto for texto in planas if "ñ" in texto or "Ñ" in texto]
        self.assertGreaterEqual(len(con_enye), 4)

        for texto in planas:
            with self.subTest(texto=texto):
                self.assertNotIn("pequen", texto.lower())
                self.assertNotIn("senal", texto.lower())
                self.assertNotIn("contrasena", texto.lower())

    def test_la_variante_con_tildes_las_lleva_de_verdad(self):
        """Si no, la casilla no cambiaria nada."""
        con_acentos = [texto for texto in self._todas("con_tildes") if ACENTOS & set(texto)]
        self.assertGreater(len(con_acentos), 20)

    def test_las_dos_variantes_son_la_misma_frase(self):
        """Quitarle las tildes al bloque tildado tiene que dar el bloque plano.

        Asi la casilla cambia la dificultad de teclear, no el texto, y anadir
        una frase a un solo bloque se detecta aqui.
        """
        for nivel in PHRASE_LEVELS:
            planas = PHRASES["sin_tildes"][nivel]
            tildadas = PHRASES["con_tildes"][nivel]
            with self.subTest(nivel=nivel):
                self.assertEqual(len(planas), len(tildadas))
                self.assertEqual(list(planas), [sin_acentos(texto) for texto in tildadas])

    def test_todas_las_frases_son_tecleables(self):
        """Sin retroceso, un caracter que no se pueda pulsar bloquearia la frase."""
        for texto in self._todas("sin_tildes") + self._todas("con_tildes"):
            for caracter in texto:
                with self.subTest(caracter=caracter, texto=texto):
                    self.assertTrue(is_typing_char(caracter))
                    # Imprimible no basta: `±` y `°` lo son y no tienen tecla.
                    self.assertIn(caracter, TECLAS_ESPANOL)


if __name__ == "__main__":
    unittest.main()
