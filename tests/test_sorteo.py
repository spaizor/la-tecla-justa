"""Pruebas del sorteo de frases sin repeticion."""

import random
import unittest

from core.ajustes import Goal, goal_from_settings, with_goal
from core.frases import PHRASE_LEVELS, phrase_variant, phrases_for
from core.sorteo import (
    deck_key,
    done_count,
    done_from_settings,
    mark_done,
    pick_phrase,
    seen_from_settings,
    with_done,
    with_seen,
)


def draw(pool, times, seen=frozenset(), current="", seed=1):
    """Saca `times` frases seguidas como lo hace la ventana, y las devuelve."""
    rng = random.Random(seed)
    drawn = []
    for _ in range(times):
        index, seen = pick_phrase(pool, seen, current, rng)
        current = pool[index]
        drawn.append(current)
    return drawn, seen


class TestVuelta(unittest.TestCase):
    def test_no_se_repite_ninguna_hasta_haber_salido_todas(self):
        for level in PHRASE_LEVELS:
            for accents in (False, True):
                pool = phrases_for(level, accents)
                with self.subTest(level=level, accents=accents):
                    drawn, _ = draw(pool, len(pool))
                    self.assertEqual(sorted(drawn), sorted(pool))

    def test_al_acabar_la_vuelta_empieza_otra_sin_repetir_la_de_pantalla(self):
        pool = ("a", "b", "c")
        for seed in range(50):
            drawn, _ = draw(pool, 9, seed=seed)
            with self.subTest(seed=seed):
                for vuelta in range(3):
                    self.assertEqual(sorted(drawn[vuelta * 3 : vuelta * 3 + 3]), ["a", "b", "c"])
                self.assertTrue(all(antes != despues for antes, despues in zip(drawn, drawn[1:])))

    def test_sigue_la_vuelta_donde_se_quedo(self):
        # Lo que se guarda al cerrar es lo que recibe la siguiente apertura.
        pool = tuple(str(n) for n in range(10))
        primeras, seen = draw(pool, 4, seed=3)
        resto, _ = draw(pool, 6, seen=seen, current=primeras[-1], seed=4)
        self.assertEqual(sorted(primeras + resto), sorted(pool))

    def test_los_indices_que_ya_no_existen_se_descartan(self):
        index, seen = pick_phrase(("a", "b"), frozenset({0, 7, -1}), rng=random.Random(0))
        self.assertEqual(index, 1)
        self.assertEqual(seen, frozenset({0, 1}))

    def test_con_una_sola_frase_se_repite_sin_romper(self):
        self.assertEqual(draw(("unica",), 3)[0], ["unica"] * 3)


class TestFrasesVistasEnAjustes(unittest.TestCase):
    def test_se_guardan_y_se_vuelven_a_leer_igual(self):
        decks = {deck_key("Facil", phrase_variant(False)): frozenset({3, 1, 2})}
        settings = with_seen({}, decks)
        self.assertEqual(settings["frases_vistas"], {"Facil|sin_tildes": [1, 2, 3]})
        self.assertEqual(seen_from_settings(settings), decks)

    def test_respetan_el_objetivo_y_el_objetivo_las_respeta(self):
        settings = with_seen(with_goal({}, Goal(60.0, 85.0)), {"Facil|sin_tildes": frozenset({1})})
        self.assertEqual(goal_from_settings(settings), Goal(60.0, 85.0))
        self.assertEqual(seen_from_settings(with_goal(settings, None)), {"Facil|sin_tildes": frozenset({1})})

    def test_lo_tocado_a_mano_se_descarta_sin_romper(self):
        for raw in (
            {},
            {"frases_vistas": [1, 2]},
            {"frases_vistas": {"Facil|sin_tildes": "1,2"}},
        ):
            with self.subTest(raw=raw):
                self.assertEqual(seen_from_settings(raw), {})
        raro = {"frases_vistas": {"Facil|sin_tildes": [1, "dos", True, 3.0, 4]}}
        self.assertEqual(seen_from_settings(raro), {"Facil|sin_tildes": frozenset({1, 4})})


class TestFrasesPendientes(unittest.TestCase):
    def test_las_completadas_no_salen(self):
        pool = tuple(str(n) for n in range(10))
        rng = random.Random(5)
        seen, current = frozenset(), ""
        for _ in range(40):
            index, seen = pick_phrase(pool, seen, current, rng, exclude=frozenset({0, 1, 2}))
            current = pool[index]
            self.assertNotIn(index, {0, 1, 2})

    def test_las_pendientes_no_se_repiten_hasta_salir_todas(self):
        pool = tuple(str(n) for n in range(10))
        exclude = frozenset({0, 1, 2, 3})
        rng = random.Random(2)
        # Las vistas traen frases completadas de antes: no deben estorbar.
        seen, current, drawn = frozenset({0, 1}), "", []
        for _ in range(6):
            index, seen = pick_phrase(pool, seen, current, rng, exclude=exclude)
            current = pool[index]
            drawn.append(index)
        self.assertEqual(sorted(drawn), [4, 5, 6, 7, 8, 9])

    def test_repetir_las_pendientes_no_olvida_las_demas(self):
        """Al desmarcar la casilla la vuelta tiene que seguir donde iba."""
        pool = tuple(str(n) for n in range(10))
        exclude = frozenset(range(7))
        _, seen = pick_phrase(pool, frozenset({0, 1, 2, 7, 8, 9}), "9", random.Random(1), exclude=exclude)
        self.assertLessEqual({0, 1, 2}, seen)
        self.assertEqual(len(seen), 4)

    def test_con_una_sola_pendiente_se_repite(self):
        pool = ("a", "b", "c")
        index, _ = pick_phrase(pool, frozenset({2}), "c", random.Random(0), exclude=frozenset({0, 1}))
        self.assertEqual(index, 2)

    def test_si_lo_excluye_todo_sigue_sacando_frase(self):
        index, _ = pick_phrase(("a", "b"), frozenset(), rng=random.Random(0), exclude=frozenset({0, 1}))
        self.assertIn(index, (0, 1))

    def test_marcar_completada(self):
        done, finished = mark_done(frozenset({1}), 3, 5)
        self.assertEqual(done, frozenset({1, 3}))
        self.assertFalse(finished)
        self.assertEqual(mark_done(done, 3, 5), (done, False))

    def test_al_completar_todas_el_bloque_vuelve_a_empezar(self):
        self.assertEqual(mark_done(frozenset({0, 1, 2}), 3, 4), (frozenset(), True))
        # Un indice perdido (frase quitada) no adelanta el final.
        self.assertEqual(mark_done(frozenset({0, 1, 9}), 2, 4), (frozenset({0, 1, 2}), False))

    def test_recuento_sin_indices_perdidos(self):
        self.assertEqual(done_count(frozenset({0, 5, 99, -1}), 10), 2)

    def test_se_guardan_aparte_de_las_vistas_y_del_objetivo(self):
        settings = with_seen(with_goal({}, Goal(60.0, 85.0)), {"Facil|sin_tildes": frozenset({1})})
        settings = with_done(settings, {"Facil|sin_tildes": frozenset({4, 2})})
        self.assertEqual(settings["frases_completadas"], {"Facil|sin_tildes": [2, 4]})
        self.assertEqual(done_from_settings(settings), {"Facil|sin_tildes": frozenset({2, 4})})
        self.assertEqual(seen_from_settings(settings), {"Facil|sin_tildes": frozenset({1})})
        self.assertEqual(goal_from_settings(settings), Goal(60.0, 85.0))
        self.assertEqual(done_from_settings({"frases_completadas": [1]}), {})


if __name__ == "__main__":
    unittest.main()
