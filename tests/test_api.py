"""Pruebas del puente con la pagina, sobre ficheros de una carpeta temporal."""

import json
import re
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from app import api as modulo
from app.api import GameApi
from core.ajustes import STYLES

ELEGIDO = {"modo": "Frases", "nivel": "Facil", "frases": 1, "duracion": 30, "tildes": False, "pendientes": False}


class TestApi(unittest.TestCase):
    def setUp(self):
        carpeta = tempfile.TemporaryDirectory()
        self.addCleanup(carpeta.cleanup)
        self.carpeta = Path(carpeta.name)
        self.historial = self.carpeta / "historial.json"
        self.ajustes = self.carpeta / "ajustes.json"
        # El log es el del proyecto: aqui no se escribe en el.
        for nombre in ("log_event", "log_warning", "log_exception"):
            parche = mock.patch.object(modulo, nombre)
            parche.start()
            self.addCleanup(parche.stop)

    def abre(self):
        return GameApi(self.historial, self.ajustes)

    def juega(self, api, segundos=10.0, **cambios):
        api.choose({**ELEGIDO, **cambios})
        return api.finish(list(api.start()["phrase"]), segundos, True)

    def test_todo_lo_que_devuelve_cabe_en_json(self):
        api = self.abre()
        for dato in (api.load(), api.choose(ELEGIDO), api.start(), api.next_phrase(["a"]), api.finish(["a"], 3, False)):
            json.dumps(dato)

    def test_avisa_de_las_frases_completadas(self):
        api = self.abre()
        api.choose({**ELEGIDO, "frases": 3, "pendientes": True, "fallos": 1})
        frase = api.start()["phrase"]
        segunda = api.next_phrase(["#", *frase])
        self.assertTrue(segunda["marked"])
        tercera = api.next_phrase(["#", "@", *segunda["phrase"]])
        self.assertFalse(tercera["marked"])
        final = api.finish(list(tercera["phrase"]), 20.0, True)
        self.assertEqual((final["marked"], final["done"]["count"]), (2, 2))
        self.assertEqual(self.abre().load()["choice"]["fallos"], 1)

    def test_guarda_la_partida_y_la_recupera(self):
        self.juega(self.abre())
        self.assertEqual(len(json.loads(self.historial.read_text(encoding="utf-8"))), 1)
        api = self.abre()
        self.assertIsNotNone(api.load()["overview"]["best"])
        self.assertEqual(api.load()["choice"]["nivel"], "Facil")

    def test_la_primera_no_es_record_y_una_mas_rapida_si(self):
        api = self.abre()
        primera = self.juega(api, 20.0)
        self.assertEqual((primera["best"], primera["is_record"]), (None, False))
        self.assertTrue(self.juega(api, 5.0)["is_record"])
        self.assertFalse(self.juega(api, 30.0)["is_record"])

    def test_los_records_no_se_mezclan(self):
        api = self.abre()
        self.juega(api)
        for cambio in ({"nivel": "Normal"}, {"frases": 3}, {"tildes": True}, {"modo": "Contrarreloj"}):
            self.assertIsNone(api.choose({**ELEGIDO, **cambio})["best"], cambio)

    def test_sin_escribir_nada_no_se_guarda_partida_pero_si_la_frase_vista(self):
        api = self.abre()
        api.choose(ELEGIDO)
        api.start()
        self.assertIsNone(api.finish([], 0, False))
        self.assertFalse(self.historial.exists())
        self.assertEqual(len(json.loads(self.ajustes.read_text(encoding="utf-8"))["frases_vistas"]["Facil|sin_tildes"]), 1)

    def test_una_cortada_no_compite_ni_mira_el_objetivo(self):
        self.ajustes.write_text('{"objetivo": {"ppm": 1, "precision": 1}}', encoding="utf-8")
        api = self.abre()
        self.juega(api, 60.0)
        api.start()
        cortada = api.finish(["#"], 1.0, False)
        self.assertEqual((cortada["completed"], cortada["is_record"], cortada["goal"]), (False, False, None))

    def test_objetivo_cumplido_y_lo_que_falta(self):
        self.ajustes.write_text('{"objetivo": {"ppm": 20, "precision": 90}}', encoding="utf-8")
        api = self.abre()
        self.assertTrue(self.juega(api, 3.0)["goal"]["met"])
        self.assertEqual(self.juega(api, 300.0)["goal"]["lacking"], ["ritmo"])
        self.assertIn("objetivo", json.loads(self.ajustes.read_text(encoding="utf-8")))

    def test_terminar_dos_veces_no_guarda_dos(self):
        api = self.abre()
        self.juega(api)
        self.assertIsNone(api.finish(["a"], 3, False))
        self.assertEqual(len(json.loads(self.historial.read_text(encoding="utf-8"))), 1)

    def test_lo_ilegible_se_aparta_y_se_avisa_una_vez(self):
        self.historial.write_text("{roto", encoding="utf-8")
        self.ajustes.write_text("{roto", encoding="utf-8")
        api = self.abre()
        self.assertEqual(len(api.load()["warnings"]), 2)
        self.assertEqual(api.load()["warnings"], [])
        self.juega(api)
        self.assertEqual((self.carpeta / "historial.json.bak").read_text(encoding="utf-8"), "{roto")
        self.assertEqual((self.carpeta / "ajustes.json.bak").read_text(encoding="utf-8"), "{roto")

    def test_ajustes_que_no_se_pueden_apartar_no_se_pisan(self):
        self.ajustes.write_text("{roto", encoding="utf-8")
        with mock.patch.object(modulo, "quarantine_file", return_value=None):
            api = self.abre()
        self.juega(api)
        api.choose({**ELEGIDO, "nivel": "Dificil"})
        api._save_preferences()
        self.assertEqual(self.ajustes.read_text(encoding="utf-8"), "{roto")

    def test_un_fallo_al_guardar_el_historial_se_avisa(self):
        api = self.abre()
        with mock.patch.object(modulo, "save_history", side_effect=OSError("disco lleno")):
            self.assertIn("disco lleno", self.juega(api)["warning"])

    def test_lo_elegido_se_guarda_al_cerrar_solo_si_cambia(self):
        api = self.abre()
        api._save_preferences()
        self.assertFalse(self.ajustes.exists())
        api.choose({**ELEGIDO, "nivel": "Dificil"})
        api._save_preferences()
        self.assertEqual(self.abre().load()["choice"]["nivel"], "Dificil")

    def test_una_eleccion_rara_se_queda_en_la_de_serie(self):
        api = self.abre()
        api.choose({"modo": "Otro", "nivel": 3, "frases": 7})
        self.assertEqual(api.load()["choice"]["modo"], "Frases")
        self.assertEqual(api.load()["choice"]["frases"], 3)

    def test_borrar_una_partida(self):
        api = self.abre()
        self.juega(api, 10.0)
        self.juega(api, 20.0)
        fecha = api.history()["games"][1]["date"]
        rapida = api.history()["games"][1]["ppm"]
        respuesta = api.delete_game(1, fecha)
        self.assertEqual((respuesta["error"], len(respuesta["history"]["games"])), ("", 1))
        self.assertNotEqual(self.abre().history()["games"][0]["ppm"], rapida)

    def test_borrar_no_toca_nada_si_la_fila_no_cuadra(self):
        api = self.abre()
        self.juega(api)
        for indice, fecha in ((0, "otra"), (5, "-"), (-1, api.history()["games"][0]["date"])):
            self.assertEqual(len(api.delete_game(indice, fecha)["history"]["games"]), 1)

    def test_si_no_se_puede_borrar_la_partida_sigue(self):
        api = self.abre()
        self.juega(api)
        with mock.patch.object(modulo, "save_history", side_effect=OSError("disco lleno")):
            respuesta = api.delete_game(0, api.history()["games"][0]["date"])
        self.assertIn("disco lleno", respuesta["error"])
        self.assertEqual(len(respuesta["history"]["games"]), 1)

    def test_fijar_y_quitar_el_objetivo_respeta_el_resto(self):
        api = self.abre()
        self.juega(api)
        self.assertEqual(api.set_goal(60, 97.5), "")
        self.assertEqual(api.choose(ELEGIDO)["goal"], {"ppm": 60, "accuracy": 97.5})
        self.assertEqual(api.progress()["goal"]["looked"], 1)
        self.assertIn("frases_vistas", json.loads(self.ajustes.read_text(encoding="utf-8")))
        self.assertEqual(api.clear_goal(), "")
        self.assertIsNone(api.progress()["goal"])

    def test_un_objetivo_imposible_no_se_guarda(self):
        api = self.abre()
        for ppm, precision in ((None, 95), (0, 95), (60, 101), (float("nan"), 95)):
            self.assertIn("de 1 a 300 ppm", api.set_goal(ppm, precision))
        self.assertFalse(self.ajustes.exists())

    def test_los_enlaces_del_readme_van_a_la_web(self):
        api = self.abre()
        with mock.patch.object(modulo.webbrowser, "open", return_value=True) as abre:
            self.assertEqual(api.open_link("LICENSE"), "")
        abre.assert_called_once_with("https://github.com/spaizor/la-tecla-justa/blob/main/LICENSE")
        with mock.patch.object(modulo.webbrowser, "open", return_value=False):
            self.assertIn("https://x.es", api.open_link("https://x.es"))

    def test_el_estilo_se_guarda_al_elegirlo_y_solo_toca_lo_suyo(self):
        api = self.abre()
        self.assertEqual(api._style, "juguete")
        api.set_goal(60, 95)
        api.set_style("papel")
        api.set_style("otro")
        self.assertEqual(self.abre()._style, "papel")
        self.assertIsNotNone(self.abre().load()["overview"]["goal"])
        self.juega(api)
        self.assertEqual(self.abre()._style, "papel")

    def test_cada_estilo_tiene_todas_sus_piezas(self):
        from app.ventana import BACKGROUNDS

        web = Path(__file__).resolve().parent.parent / "web"
        page = (web / "index.html").read_text(encoding="utf-8")
        scenes = (web / "estilos.js").read_text(encoding="utf-8")
        self.assertEqual(set(BACKGROUNDS), set(STYLES))
        for style in STYLES:
            with self.subTest(style=style):
                self.assertIn(f'href="estilos/{style}.css"', page)
                self.assertIn(f"\n  {style}: {{", scenes)
                css = (web / "estilos" / f"{style}.css").read_text(encoding="utf-8")
                self.assertIn(f"--back:{BACKGROUNDS[style]};", css)
                for font in re.findall(r"url\(\.\./fuentes/(\w+)\.woff2\)", css):
                    self.assertTrue((web / "fuentes" / f"{font}.woff2").exists(), font)
                    self.assertTrue((web / "fuentes" / f"{font}-OFL.txt").exists(), font)

    def test_un_estilo_desconocido_es_el_de_serie(self):
        for valor in ('"neon"', "3", "[]", "null"):
            self.ajustes.write_text(f'{{"estilo": {valor}}}', encoding="utf-8")
            self.assertEqual(self.abre()._style, "juguete")

    def test_el_rival_es_el_record_y_si_no_el_objetivo(self):
        api = self.abre()
        api.choose(ELEGIDO)
        self.assertIsNone(api.start()["rival"])
        api.set_goal(60, 95)
        self.assertEqual(api.start()["rival"], {"name": "Objetivo", "ppm": 60})
        ppm = self.juega(api)["ppm"]
        self.assertEqual(api.start()["rival"]["name"], "Récord")
        self.assertAlmostEqual(api.start()["rival"]["ppm"], ppm, places=2)


if __name__ == "__main__":
    unittest.main()
