"""Pruebas del fichero de ajustes, donde se guarda el objetivo.

Tocan disco, pero solo un directorio temporal propio, igual que las del
fichero del historial.
"""

import json
import tempfile
import unittest
from pathlib import Path

from core.ajustes import (
    Goal,
    Preferences,
    UnreadableSettings,
    goal_from_settings,
    load_settings,
    preferences_from_settings,
    read_settings,
    save_settings,
    settings_to_update,
    valid_goal,
    with_goal,
    with_preferences,
)


class TestFicheroDeAjustes(unittest.TestCase):
    def setUp(self):
        self._temp = tempfile.TemporaryDirectory()
        self.addCleanup(self._temp.cleanup)
        self.path = Path(self._temp.name) / "ajustes.json"

    def test_sin_fichero_no_hay_objetivo(self):
        settings = read_settings(self.path)
        self.assertEqual(settings, {})
        self.assertIsNone(goal_from_settings(settings))

    def test_un_fichero_ilegible_es_un_juego_sin_objetivo(self):
        self.path.write_text("{esto no es json", encoding="utf-8")
        self.assertEqual(read_settings(self.path), {})
        self.path.write_text("[1, 2]", encoding="utf-8")
        self.assertEqual(read_settings(self.path), {})

    def test_con_bom_se_lee_igual(self):
        """El Bloc de notas y PowerShell pueden anadirlo al guardar."""
        self.path.write_text('{"frases_completadas": {"Facil|sin_tildes": [1]}}', encoding="utf-8-sig")
        self.assertEqual(load_settings(self.path), {"frases_completadas": {"Facil|sin_tildes": [1]}})

    def test_un_fichero_ilegible_se_distingue_de_uno_que_no_existe(self):
        self.assertEqual(load_settings(self.path), {})
        for contenido in ("{esto no es json", "[1, 2]", ""):
            with self.subTest(contenido=contenido):
                self.path.write_text(contenido, encoding="utf-8")
                with self.assertRaises(UnreadableSettings):
                    load_settings(self.path)

    def test_antes_de_escribir_encima_se_aparta_lo_ilegible(self):
        self.path.write_text("{a medias", encoding="utf-8")
        save_settings(self.path, with_goal(settings_to_update(self.path), Goal(60.0, 97.0)))
        copia = self.path.with_name("ajustes.json.bak")
        self.assertEqual(copia.read_text(encoding="utf-8"), "{a medias")
        self.assertEqual(goal_from_settings(load_settings(self.path)), Goal(60.0, 97.0))

    def test_el_objetivo_guardado_se_vuelve_a_leer_igual(self):
        save_settings(self.path, with_goal({}, Goal(60.0, 97.5)))
        self.assertEqual(goal_from_settings(read_settings(self.path)), Goal(60.0, 97.5))

    def test_el_guardado_no_deja_el_temporal_por_medio(self):
        save_settings(self.path, with_goal({}, Goal(60.0, 97.0)))
        self.assertEqual([item.name for item in self.path.parent.iterdir()], [self.path.name])

    def test_fijar_o_quitar_el_objetivo_respeta_los_demas_ajustes(self):
        settings = with_goal({"otro": 1}, Goal(60.0, 97.0))
        self.assertEqual(settings["otro"], 1)
        self.assertNotIn("objetivo", with_goal(settings, None))
        self.assertEqual(with_goal(settings, None)["otro"], 1)

    def test_with_goal_no_toca_el_diccionario_original(self):
        original = {"otro": 1}
        with_goal(original, Goal(60.0, 97.0))
        self.assertEqual(original, {"otro": 1})


class TestObjetivoValido(unittest.TestCase):
    def test_un_objetivo_fuera_de_rango_no_vale(self):
        self.assertTrue(valid_goal(60.0, 97.0))
        self.assertFalse(valid_goal(0.0, 97.0))
        self.assertFalse(valid_goal(60.0, 100.5))
        self.assertFalse(valid_goal(float("nan"), 97.0))

    def test_un_objetivo_tocado_a_mano_se_descarta_sin_romper(self):
        for raw in (
            {"objetivo": {"ppm": "rapido", "precision": 97}},
            {"objetivo": {"ppm": 60}},
            {"objetivo": {"ppm": 900, "precision": 97}},
            {"objetivo": [60, 97]},
        ):
            with self.subTest(raw=json.dumps(raw)):
                self.assertIsNone(goal_from_settings(raw))

    def test_los_enteros_tambien_valen(self):
        self.assertEqual(goal_from_settings({"objetivo": {"ppm": 60, "precision": 97}}), Goal(60.0, 97.0))


class TestPreferencias(unittest.TestCase):
    ELEGIDO = Preferences("Contrarreloj", "Dificil", "10", "120", True, True, "2")

    def test_lo_guardado_se_vuelve_a_leer_igual(self):
        settings = json.loads(json.dumps(with_preferences({}, self.ELEGIDO)))
        self.assertEqual(preferences_from_settings(settings), self.ELEGIDO)

    def test_sin_preferencias_valen_las_de_serie(self):
        for raw in ({}, {"preferencias": None}, {"preferencias": [1]}, {"preferencias": {}}):
            with self.subTest(raw=raw):
                self.assertEqual(preferences_from_settings(raw), Preferences())

    def test_un_valor_que_no_existe_no_arrastra_a_los_demas(self):
        guardado = with_preferences({}, self.ELEGIDO)["preferencias"]
        de_serie = with_preferences({}, Preferences())["preferencias"]
        malos = {
            "modo": "Infinito",
            "nivel": "Difícil",
            "frases": 4,
            "duracion": [60],
            "tildes": "si",
            "pendientes": 1,
            "fallos": 9,
        }
        for clave, malo in malos.items():
            with self.subTest(clave=clave):
                leido = preferences_from_settings({"preferencias": {**guardado, clave: malo}})
                self.assertEqual(
                    with_preferences({}, leido)["preferencias"],
                    {**guardado, clave: de_serie[clave]},
                )

    def test_guardarlas_respeta_los_demas_ajustes(self):
        settings = with_preferences(with_goal({"otro": 1}, Goal(60.0, 97.0)), self.ELEGIDO)
        self.assertEqual(settings["otro"], 1)
        self.assertEqual(goal_from_settings(settings), Goal(60.0, 97.0))
        self.assertEqual(preferences_from_settings(with_goal(settings, None)), self.ELEGIDO)


if __name__ == "__main__":
    unittest.main()
