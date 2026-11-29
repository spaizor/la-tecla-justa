"""Pruebas de los textos con cantidad y de la copia unica por carpeta."""

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from utils.textos import count_text
from utils.windows import claim_instance, instance_name

RAIZ = Path(__file__).resolve().parents[1]


class TestTextos(unittest.TestCase):
    def test_el_nombre_concuerda_con_la_cantidad(self):
        textos = [count_text(cantidad, "partida", "partidas") for cantidad in (0, 1, 2)]
        self.assertEqual(textos, ["0 partidas", "1 partida", "2 partidas"])


class TestCopiaUnica(unittest.TestCase):
    def test_la_misma_carpeta_da_el_mismo_nombre(self):
        self.assertEqual(instance_name(Path("C:/Juegos/Tecla")), instance_name(Path("c:\\juegos\\tecla\\")))
        self.assertNotEqual(instance_name(Path("C:/Juegos/Tecla")), instance_name(Path("C:/Juegos/Otra")))

    def test_otro_proceso_no_puede_quedarse_con_la_misma_carpeta(self):
        codigo = "import sys; from utils.windows import claim_instance; print(claim_instance(sys.argv[1]))"

        def otro_proceso(carpeta):
            salida = subprocess.run(
                [sys.executable, "-c", codigo, carpeta],
                cwd=RAIZ,
                capture_output=True,
                text=True,
                check=True,
            )
            return salida.stdout.strip()

        with tempfile.TemporaryDirectory() as mia, tempfile.TemporaryDirectory() as otra:
            # Al acabar el proceso la suelta, y despues se puede volver a coger.
            self.assertEqual(otro_proceso(mia), "True")
            self.assertTrue(claim_instance(Path(mia)))
            self.assertEqual(otro_proceso(mia), "False")
            self.assertEqual(otro_proceso(otra), "True")


if __name__ == "__main__":
    unittest.main()
