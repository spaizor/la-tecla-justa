"""Pruebas de lo que se le manda a la pagina para el historial y la progresion."""

import json
import unittest

from app.informes import game_length, history_report, progress_report, readme_report
from core.ajustes import Goal
from utils.readme import read_readme


def partida(ppm, precision="95.0%", **cambios):
    return {
        "timestamp": "01-01-2027 10:00",
        "mode": "Frases",
        "level": "Facil",
        "accents": False,
        "duration_seconds": 65.2,
        "errors": 2,
        "accuracy": precision,
        "ppm": f"{ppm:.1f}",
        "ppm_value": ppm,
        "completed_phrases": 3,
        "length": 3,
        "completed": True,
        **cambios,
    }


class TestHistorial(unittest.TestCase):
    def test_una_fila_por_partida_en_el_mismo_orden(self):
        informe = history_report([partida(50), partida(60, level="Dificil", accents=True)], None)
        filas = informe["games"]
        self.assertEqual([fila["name"] for fila in filas], ["Frases · Fácil", "Frases · Difícil"])
        self.assertEqual((filas[0]["time"], filas[0]["length"], filas[1]["accents"]), ("1:05", "3 frases", True))
        self.assertEqual((informe["best"]["ppm"], informe["best"]["name"]), (60, "Frases · Difícil"))

    def test_las_incompletas_ni_son_la_mejor_ni_cumplen_el_objetivo(self):
        informe = history_report([partida(200, completed=False), partida(70), partida(70, "80.0%")], Goal(60, 90))
        self.assertEqual([fila["goal"] for fila in informe["games"]], [False, True, False])
        self.assertEqual(informe["best"]["ppm"], 70)

    def test_sin_partidas(self):
        self.assertEqual(history_report([], None)["games"], [])
        self.assertIsNone(history_report([], None)["best"])

    def test_un_registro_vacio_no_lo_tumba(self):
        fila = history_report([{}], Goal(60, 90))["games"][0]
        self.assertEqual((fila["name"], fila["length"], fila["phrases"]), ("-", "", None))

    def test_longitud(self):
        self.assertEqual(game_length(partida(50, length=1)), "1 frase")
        self.assertEqual(game_length(partida(50, mode="Contrarreloj", length=60)), "60 s")


class TestProgresion(unittest.TestCase):
    def test_las_series_van_de_la_mas_antigua_a_la_ultima(self):
        informe = progress_report([partida(70), partida(60), partida(50)], None, {})
        self.assertEqual(informe["ppm"]["values"], [50, 60, 70])
        self.assertEqual(informe["ppm"]["smooth"], [50, 55, 60])
        self.assertIsNone(informe["ppm"]["trend"])

    def test_la_tendencia_sale_con_dos_tramos(self):
        informe = progress_report([partida(60)] * 5 + [partida(50)] * 5, None, {})
        self.assertAlmostEqual(informe["ppm"]["trend"], 10)
        self.assertAlmostEqual(informe["accuracy"]["trend"], 0)

    def test_filtro_y_total(self):
        partidas = [partida(50), partida(60, mode="Contrarreloj", length=30), partida(90, completed=False)]
        informe = progress_report(partidas, None, {}, mode="Contrarreloj")
        self.assertEqual((informe["total"], informe["stats"]["games"]), (2, 1))
        self.assertEqual([grupo["label"] for grupo in informe["groups"]], ["Contrarreloj · Fácil"])
        todo = progress_report(partidas, None, {})["groups"]
        self.assertEqual([grupo["label"] for grupo in todo], ["Contrarreloj · Fácil", "Frases · Fácil", "Total"])

    def test_objetivo_sobre_las_ultimas(self):
        informe = progress_report([partida(70)] * 3 + [partida(40)] * 12, Goal(60, 90), {})
        self.assertEqual((informe["goal"]["hits"], informe["goal"]["looked"]), (3, 10))

    def test_teclas_flojas_solo_de_las_partidas_con_recuento(self):
        con_datos = partida(50, key_presses={"b": 20, "a": 30}, key_misses={"b": 5})
        teclas = progress_report([con_datos, partida(50)], None, {})["keys"]
        self.assertEqual(teclas["games"], 1)
        self.assertEqual([(item["key"], item["rate"]) for item in teclas["items"]], [("b", 25.0)])

    def test_bloques_completados(self):
        bloques = progress_report([], None, {"Dificil|con_tildes": frozenset({1, 2})})["blocks"]
        self.assertEqual(len(bloques), 6)
        self.assertEqual(bloques[-1], {"name": "Difícil con tildes", "done": 2, "total": 300})

    def test_todo_cabe_en_json(self):
        json.dumps(progress_report([partida(50), {}], Goal(60, 90), {}))


class TestReadme(unittest.TestCase):
    def test_los_enlaces_internos_llevan_a_un_titulo(self):
        bloques = readme_report(read_readme())
        json.dumps(bloques)
        anclas = {bloque["anchor"] for bloque in bloques if bloque["type"] == "heading"}
        enlaces = {
            trozo["link"][1:]
            for bloque in bloques
            if bloque["type"] == "paragraph"
            for trozo in bloque["spans"]
            if trozo["link"].startswith("#")
        }
        self.assertTrue(enlaces)
        self.assertLessEqual(enlaces, anclas)


if __name__ == "__main__":
    unittest.main()
