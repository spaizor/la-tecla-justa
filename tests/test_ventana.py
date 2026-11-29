"""Pruebas de las cuentas de escala y tamano de las ventanas.

Solo las cuentas: no abren ninguna ventana.
"""

import unittest

from ui.ventana import MIN_SCALE, NEEDED_SIZE, fit_scale, fit_size


class TestEscala(unittest.TestCase):
    def test_si_cabe_manda_la_escala_de_windows(self):
        self.assertEqual(fit_scale(1.0, (3400, 1350)), 1.0)
        # Portatil de 1920x1080 al 150 %, sin barra de tareas ni marco.
        self.assertEqual(fit_scale(1.5, (1893, 945)), 1.5)

    def test_si_no_cabe_se_reduce_lo_justo(self):
        escala = fit_scale(1.75, (1888, 922))
        self.assertLess(escala, 1.75)
        self.assertLessEqual(round(NEEDED_SIZE[0] * escala), 1888)
        self.assertLessEqual(round(NEEDED_SIZE[1] * escala), 922)

    def test_nunca_baja_de_lo_legible(self):
        self.assertEqual(fit_scale(1.0, (640, 400)), MIN_SCALE)


class TestTamano(unittest.TestCase):
    def test_en_una_pantalla_grande_se_abre_como_se_pide(self):
        self.assertEqual(fit_size((1460, 820), (1185, 580), (3400, 1350)), ((1460, 820), (1185, 580)))

    def test_no_se_sale_de_la_pantalla(self):
        tamano, minimo = fit_size((1460, 820), (1185, 580), (1262, 638))
        self.assertEqual(tamano, (1262, 638))
        self.assertEqual(minimo, (1185, 580))

    def test_el_minimo_tampoco_pasa_de_la_pantalla(self):
        self.assertEqual(fit_size((1460, 820), (1185, 580), (1000, 500)), ((1000, 500), (1000, 500)))


if __name__ == "__main__":
    unittest.main()
