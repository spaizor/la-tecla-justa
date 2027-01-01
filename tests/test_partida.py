"""Pruebas de la partida: frases, repaso de las teclas y resultado."""

import random
import unittest

from core.ajustes import Preferences
from core.frases import phrases_for
from core.partida import GameSession

FECHA = "01-01-2027 10:00"


def partida(seen=None, done=None, **elegido):
    return GameSession(
        Preferences(**elegido), {} if seen is None else seen, {} if done is None else done, random.Random(5)
    )


class TestPartida(unittest.TestCase):
    def test_la_tecla_equivocada_no_avanza_y_cuenta(self):
        juego = partida(phrase_count="1")
        frase = juego.phrase
        resultado = juego.finish(["#", *frase], 12.0, True, FECHA)
        self.assertEqual((resultado.errors, resultado.keystrokes), (1, len(frase) + 1))
        self.assertEqual(resultado.correct_chars, len(frase))
        self.assertEqual(resultado.key_misses, {frase[0].lower(): 1})
        self.assertAlmostEqual(resultado.ppm, len(frase) / 5 / (12 / 60))
        self.assertTrue(resultado.completed)
        self.assertEqual((resultado.length, resultado.completed_phrases), (1, 1))

    def test_la_misma_tecla_equivocada_mantenida_cuenta_una_vez(self):
        resultado = partida().finish(["#", "#", "#", "@", "#"], 5.0, False, FECHA)
        self.assertEqual(resultado.errors, 3)

    def test_una_tecla_muerta_mal_compuesta_es_un_fallo(self):
        juego = partida()
        resultado = juego.finish(["´x", juego.phrase[0]], 5.0, False, FECHA)
        self.assertEqual((resultado.errors, resultado.correct_chars), (1, 1))

    def test_lo_que_no_es_texto_no_cuenta(self):
        juego = partida()
        juego.finish(["", "\x08", "\t"], 5.0, False, FECHA)
        self.assertFalse(juego.started)

    def test_lo_tecleado_de_mas_no_pasa_a_la_frase_siguiente(self):
        juego = partida()
        juego.next_phrase([*juego.phrase, "x", "y"])
        self.assertEqual(juego.tally.errors, 0)

    def test_una_frase_a_medias_queda_como_saltada(self):
        juego = partida()
        juego.next_phrase(juego.phrase[:3])
        self.assertEqual((juego.tally.completed_phrases, juego.tally.correct_chars), (0, 3))

    def test_saltar_mas_de_la_mitad_la_deja_incompleta(self):
        juego = partida(phrase_count="3")
        juego.next_phrase(juego.phrase)
        juego.next_phrase([])
        self.assertFalse(juego.finish([], 9.0, True, FECHA).completed)

    def test_contrarreloj_cuenta_los_segundos(self):
        juego = partida(mode="Contrarreloj", duration="30")
        resultado = juego.finish(juego.phrase[:4], 30.1, True, FECHA)
        self.assertEqual((resultado.length, resultado.completed, resultado.completed_phrases), (30, True, 0))

    def test_no_repite_frases_en_la_misma_vuelta(self):
        vistas = {}
        juego = partida(seen=vistas, mode="Contrarreloj")
        salidas = [juego.phrase, *(juego.next_phrase([]) for _ in range(299))]
        self.assertEqual(len(set(salidas)), 300)
        self.assertEqual(len(vistas["Normal|sin_tildes"]), 300)


class TestPendientes(unittest.TestCase):
    def test_solo_se_apunta_la_escrita_sin_fallos(self):
        hechas = {}
        juego = partida(done=hechas, pending=True)
        primera = juego.index
        juego.next_phrase(juego.phrase)
        juego.next_phrase(["#", *juego.phrase])
        self.assertEqual(hechas, {"Normal|sin_tildes": frozenset({primera})})

    def test_con_margen_se_apunta_hasta_ese_numero_de_fallos(self):
        hechas = {}
        juego = partida(done=hechas, pending=True, tolerance="1")
        primera = juego.index
        juego.next_phrase(["#", *juego.phrase])
        juego.next_phrase(["#", "@", *juego.phrase])
        self.assertEqual(hechas, {"Normal|sin_tildes": frozenset({primera})})
        self.assertEqual(juego.marked, 1)

    def test_saltarla_no_la_completa_aunque_haya_margen(self):
        juego = partida(pending=True, tolerance="3")
        juego.next_phrase(juego.phrase[:3])
        self.assertEqual(juego.marked, 0)

    def test_sin_la_casilla_no_se_apunta_nada(self):
        hechas = {}
        juego = partida(done=hechas)
        juego.next_phrase(juego.phrase)
        self.assertEqual(hechas, {})

    def test_las_completadas_no_salen_y_al_acabar_el_bloque_avisa(self):
        total = len(phrases_for("Facil", True))
        hechas = {"Facil|con_tildes": frozenset(range(total)) - {7}}
        juego = partida(done=hechas, level="Facil", accents=True, pending=True)
        self.assertEqual(juego.index, 7)
        juego.finish(juego.phrase, 5.0, True, FECHA)
        self.assertTrue(juego.block_finished)
        self.assertEqual(hechas["Facil|con_tildes"], frozenset())


if __name__ == "__main__":
    unittest.main()
