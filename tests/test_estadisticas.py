"""Pruebas del analisis del historial que alimenta la ventana de progresion."""

import unittest

from core.estadisticas import (
    accuracy_series,
    available_levels,
    available_modes,
    filter_records,
    goal_hits,
    has_key_data,
    key_label,
    key_totals,
    meets_goal,
    most_missed,
    moving_average,
    ppm_series,
    previous_best,
    record_accuracy,
    stats_by_mode,
    summarize,
    trend,
    weak_keys,
)


def make_record(ppm: float, accuracy: str, mode: str = "Frases", level: str = "Normal", errors: int = 0) -> dict:
    """Registro con la misma forma que el que escribe `record_from_result`."""
    return {
        "timestamp": "01-01-2026 10:00",
        "mode": mode,
        "level": level,
        "accuracy": accuracy,
        "ppm": f"{ppm:.1f}",
        "ppm_value": ppm,
        "errors": errors,
        "length": 3,
    }


class TestLecturaDefensiva(unittest.TestCase):
    """El JSON se puede editar a mano: nada de esto debe reventar."""

    def test_precision_llega_formateada_con_simbolo(self):
        self.assertAlmostEqual(record_accuracy({"accuracy": "86.8%"}), 86.8)

    def test_precision_numerica_tambien_vale(self):
        self.assertAlmostEqual(record_accuracy({"accuracy": 91.5}), 91.5)

    def test_precision_ilegible_no_cuenta_en_vez_de_romper(self):
        self.assertEqual(record_accuracy({"accuracy": "ochenta"}), 0.0)
        self.assertEqual(record_accuracy({}), 0.0)

    def test_resumen_de_historial_vacio_no_divide_entre_cero(self):
        stats = summarize([])
        self.assertEqual(stats.games, 0)
        self.assertEqual(stats.ppm_avg, 0.0)


class TestRecordConPartidasCortadas(unittest.TestCase):
    def test_una_partida_cortada_no_es_el_record(self):
        cortada = {**make_record(240.0, "100%"), "accents": False, "completed": False}
        buena = {**make_record(50.0, "95%"), "accents": False}
        self.assertEqual(previous_best([cortada, buena], "Frases", "Normal", False, 3), 50.0)
        self.assertIsNone(previous_best([cortada], "Frases", "Normal", False, 3))


class TestFiltros(unittest.TestCase):
    def setUp(self):
        self.records = [
            make_record(40.0, "90.0%", mode="Frases", level="Facil"),
            make_record(30.0, "80.0%", mode="Contrarreloj", level="Normal"),
            make_record(50.0, "95.0%", mode="Frases", level="Normal"),
        ]

    def test_filtro_vacio_devuelve_todo(self):
        self.assertEqual(len(filter_records(self.records)), 3)

    def test_modo_y_nivel_se_combinan(self):
        result = filter_records(self.records, mode="Frases", level="Normal")
        self.assertEqual(len(result), 1)
        self.assertAlmostEqual(result[0]["ppm_value"], 50.0)

    def test_los_niveles_van_de_facil_a_dificil_no_alfabeticos(self):
        records = [
            make_record(1.0, "1%", level="Dificil"),
            make_record(1.0, "1%", level="Normal"),
            make_record(1.0, "1%", level="Facil"),
        ]
        self.assertEqual(available_levels(records), ["Facil", "Normal", "Dificil"])

    def test_los_modos_salen_sin_repetir(self):
        self.assertEqual(available_modes(self.records), ["Contrarreloj", "Frases"])


class TestResumen(unittest.TestCase):
    def test_medias_y_mejor_marca(self):
        stats = summarize([make_record(40.0, "90.0%", errors=4), make_record(60.0, "80.0%", errors=6)])
        self.assertEqual(stats.games, 2)
        self.assertAlmostEqual(stats.ppm_avg, 50.0)
        self.assertAlmostEqual(stats.ppm_best, 60.0)
        self.assertAlmostEqual(stats.accuracy_avg, 85.0)
        self.assertEqual(stats.errors_total, 10)

    def test_el_desglose_agrupa_por_modo_y_dificultad(self):
        records = [
            make_record(40.0, "90.0%", mode="Frases", level="Facil"),
            make_record(60.0, "90.0%", mode="Frases", level="Facil"),
            make_record(30.0, "70.0%", mode="Frases", level="Dificil"),
        ]
        groups = {group.label: group for group in stats_by_mode(records)}
        self.assertEqual(sorted(groups), ["Frases (D)", "Frases (F)"])
        self.assertEqual(groups["Frases (F)"].games, 2)
        self.assertAlmostEqual(groups["Frases (F)"].ppm_avg, 50.0)

    def test_las_tildes_se_filtran_y_se_desglosan_aparte(self):
        records = [
            {**make_record(40.0, "90.0%"), "accents": True},
            {**make_record(60.0, "95.0%"), "accents": False},
            {**make_record(50.0, "92.0%"), "accents": "raro"},
        ]
        self.assertEqual(ppm_series(filter_records(records, accents=False)), [60.0])
        self.assertEqual(ppm_series(filter_records(records, accents=True)), [40.0])
        self.assertEqual(len(filter_records(records)), 3)
        groups = [(group.label, group.accents, group.ppm_avg) for group in stats_by_mode(records)]
        self.assertEqual(
            groups,
            [("Frases (N)", False, 60.0), ("Frases (N)", True, 40.0), ("Frases (N)", None, 50.0)],
        )


class TestSeries(unittest.TestCase):
    def test_la_serie_va_de_la_mas_antigua_a_la_mas_reciente(self):
        # El historial se guarda al reves, con la ultima partida arriba.
        records = [make_record(50.0, "90.0%"), make_record(40.0, "80.0%")]
        self.assertEqual(ppm_series(records), [40.0, 50.0])
        self.assertEqual(accuracy_series(records), [80.0, 90.0])

    def test_la_media_movil_mide_lo_mismo_que_la_serie(self):
        values = [10.0, 20.0, 30.0, 40.0]
        smooth = moving_average(values, window=2)
        self.assertEqual(len(smooth), len(values))
        # El primer punto no tiene ventana completa: promedia lo que hay.
        self.assertAlmostEqual(smooth[0], 10.0)
        self.assertAlmostEqual(smooth[1], 15.0)
        self.assertAlmostEqual(smooth[3], 35.0)

    def test_la_media_movil_de_una_serie_vacia_no_falla(self):
        self.assertEqual(moving_average([], window=3), [])

    def test_la_tendencia_compara_los_dos_ultimos_tramos(self):
        self.assertAlmostEqual(trend([10.0, 10.0, 20.0, 20.0], window=2), 10.0)

    def test_sin_dos_tramos_completos_no_hay_tendencia(self):
        self.assertEqual(trend([10.0, 20.0, 30.0], window=2), 0.0)


def with_keys(record: dict, presses: dict, misses: dict) -> dict:
    """El mismo registro con el recuento por tecla que guardan las partidas nuevas."""
    return {**record, "key_presses": presses, "key_misses": misses}


class TestTeclas(unittest.TestCase):
    def test_suma_las_teclas_de_varias_partidas(self):
        records = [
            with_keys(make_record(40.0, "90%"), {"a": 10, "ñ": 4}, {"ñ": 2}),
            with_keys(make_record(40.0, "90%"), {"a": 10, "ñ": 6}, {"a": 1}),
        ]
        totals = {item.key: (item.presses, item.misses) for item in key_totals(records)}
        self.assertEqual(totals, {"a": (20, 1), "ñ": (10, 2)})

    def test_las_partidas_antiguas_no_cuentan_ni_rompen(self):
        records = [make_record(40.0, "90%"), with_keys(make_record(40.0, "90%"), {"a": 5}, {})]
        self.assertFalse(has_key_data(records[0]))
        self.assertTrue(has_key_data(records[1]))
        self.assertEqual([(item.key, item.presses) for item in key_totals(records)], [("a", 5)])

    def test_una_partida_sin_fallos_si_tiene_datos(self):
        record = with_keys(make_record(40.0, "100%"), {"a": 5}, {})
        self.assertTrue(has_key_data(record))

    def test_un_recuento_tocado_a_mano_no_pasa_del_cien(self):
        records = [
            with_keys(
                make_record(40.0, "90%"),
                {"a": 2, "b": "mucho", "cd": 3, "E": 4},
                {"a": 9, "z": 3},
            )
        ]
        totals = {item.key: (item.presses, item.misses) for item in key_totals(records)}
        # La `E` se junta con la `e`, lo ilegible se descarta y los fallos se
        # recortan a las pulsaciones; la `z` sin pulsaciones no aparece.
        self.assertEqual(totals, {"a": (2, 2), "e": (4, 0)})

    def test_las_flojas_van_por_tasa_y_piden_un_minimo(self):
        records = [
            with_keys(
                make_record(40.0, "90%"),
                {"e": 200, "ñ": 10, "@": 1, "q": 20},
                {"e": 8, "ñ": 3, "@": 1, "q": 2},
            )
        ]
        weak = weak_keys(key_totals(records), min_presses=10)
        # La `e` tiene mas fallos pero menos tasa, y la `@` no llega al minimo.
        self.assertEqual([item.key for item in weak], ["ñ", "q", "e"])
        self.assertAlmostEqual(weak[0].miss_rate, 30.0)

    def test_en_una_partida_van_por_numero_de_fallos(self):
        records = [with_keys(make_record(40.0, "90%"), {"e": 50, "ñ": 2, "a": 30}, {"e": 3, "ñ": 2})]
        self.assertEqual([item.key for item in most_missed(key_totals(records))], ["e", "ñ"])

    def test_el_espacio_tiene_nombre(self):
        self.assertEqual(key_label(" "), "espacio")
        self.assertEqual(key_label("ñ"), "ñ")


class TestRecord(unittest.TestCase):
    def setUp(self):
        self.records = [
            {**make_record(55.0, "95%", mode="Frases", level="Normal"), "accents": True},
            {**make_record(50.0, "95%", mode="Frases", level="Normal"), "accents": False},
            {**make_record(70.0, "95%", mode="Frases", level="Facil"), "accents": False},
            {**make_record(45.0, "95%", mode="Frases", level="Normal"), "accents": False},
        ]

    def test_compara_con_el_mismo_modo_nivel_y_tildes(self):
        self.assertAlmostEqual(previous_best(self.records, "Frases", "Normal", False, 3), 50.0)
        self.assertAlmostEqual(previous_best(self.records, "Frases", "Normal", True, 3), 55.0)

    def test_cada_longitud_tiene_su_record(self):
        corta = {**make_record(90.0, "95%"), "accents": False, "length": 1}
        records = [corta, *self.records]
        self.assertAlmostEqual(previous_best(records, "Frases", "Normal", False, 3), 50.0)
        self.assertAlmostEqual(previous_best(records, "Frases", "Normal", False, 1), 90.0)
        self.assertIsNone(previous_best(records, "Frases", "Normal", False, 10))

    def test_sin_partidas_del_grupo_no_hay_record_que_batir(self):
        self.assertIsNone(previous_best(self.records, "Contrarreloj", "Normal", False, 3))
        self.assertIsNone(previous_best([], "Frases", "Normal", False, 3))


class TestObjetivo(unittest.TestCase):
    def test_cumplir_es_llegar_a_las_dos_cifras_a_la_vez(self):
        records = [
            make_record(65.0, "98.0%"),  # cumple
            make_record(70.0, "85.0%"),  # rapida pero imprecisa
            make_record(40.0, "99.0%"),  # precisa pero lenta
            make_record(60.0, "97.0%"),  # justo en el limite: cumple
        ]
        self.assertEqual(goal_hits(records, 60.0, 97.0), (2, 4))

    def test_solo_mira_las_partidas_mas_recientes(self):
        # La ultima partida va arriba: las recientes son las primeras.
        records = [make_record(10.0, "50%")] * 3 + [make_record(90.0, "100%")] * 3
        self.assertEqual(goal_hits(records, 60.0, 97.0, window=3), (0, 3))

    def test_sin_partidas_no_cumple_ninguna(self):
        self.assertEqual(goal_hits([], 60.0, 97.0), (0, 0))

    def test_una_partida_cumple_con_las_dos_cifras(self):
        self.assertTrue(meets_goal(make_record(66.4, "86.1%"), 60.0, 85.0))
        self.assertTrue(meets_goal(make_record(60.0, "85.0%"), 60.0, 85.0))
        self.assertFalse(meets_goal(make_record(59.9, "99.0%"), 60.0, 85.0))
        self.assertFalse(meets_goal(make_record(70.0, "84.9%"), 60.0, 85.0))


if __name__ == "__main__":
    unittest.main()
