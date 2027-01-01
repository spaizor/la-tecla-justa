"""Pruebas del interprete de Markdown y de los README de verdad."""

import unittest
from pathlib import Path

from utils.markdown import (
    BULLET,
    Code,
    Heading,
    Paragraph,
    Span,
    Table,
    heading_anchor,
    parse_inline,
    parse_markdown,
    plain_text,
)

RAIZ = Path(__file__).resolve().parents[1]


def trozos(bloques):
    """Todos los trozos de texto de una lista de bloques, tambien los de las tablas."""
    for bloque in bloques:
        if isinstance(bloque, Paragraph):
            yield from bloque.spans
        elif isinstance(bloque, Table):
            for fila in bloque.rows:
                for celda in fila:
                    yield from celda


class TestEnLinea(unittest.TestCase):
    def test_separa_los_estilos(self):
        self.assertEqual(
            parse_inline("Pulsa **Iniciar** o *F5* en `main.py`."),
            [
                Span("Pulsa "),
                Span("Iniciar", "bold"),
                Span(" o "),
                Span("F5", "italic"),
                Span(" en "),
                Span("main.py", "code"),
                Span("."),
            ],
        )

    def test_un_enlace_conserva_el_estilo_de_fuera(self):
        self.assertEqual(parse_inline("*[Inglés](README.en.md)*"), [Span("Inglés", "italic", "README.en.md")])

    def test_una_imagen_se_queda_en_su_descripcion(self):
        self.assertEqual(parse_inline("![Partida](a.png)"), [Span("Imagen: Partida", "", "a.png")])

    def test_dentro_del_codigo_no_se_interpreta_nada(self):
        self.assertEqual(parse_inline("`**a** [b](c)`"), [Span("**a** [b](c)", "code")])

    def test_los_simbolos_sueltos_son_texto(self):
        for texto in ("2 * 3 * 4", "a [b] c", "fin `", "**sin cerrar"):
            self.assertEqual(parse_inline(texto), [Span(texto)])


class TestBloques(unittest.TestCase):
    def test_las_lineas_seguidas_son_un_solo_parrafo(self):
        self.assertEqual(
            parse_markdown("uno **dos\ntres** cuatro\n\ncinco"),
            [Paragraph([Span("uno "), Span("dos tres", "bold"), Span(" cuatro")]), Paragraph([Span("cinco")])],
        )

    def test_listas_con_lineas_de_continuacion(self):
        self.assertEqual(
            parse_markdown("- uno\n  sigue\n- dos\n\n1. tres"),
            [
                Paragraph([Span("uno sigue")], BULLET),
                Paragraph([Span("dos")], BULLET),
                Paragraph([Span("tres")], "1."),
            ],
        )

    def test_el_codigo_se_deja_como_esta(self):
        self.assertEqual(
            parse_markdown("```powershell\n# no es titulo\n\n  - ni lista\n```\nfin"),
            [Code("# no es titulo\n\n  - ni lista"), Paragraph([Span("fin")])],
        )

    def test_tabla(self):
        self.assertEqual(
            parse_markdown("| A | B |\n|---|---|\n| `x` | y |"),
            [Table([[[Span("A")], [Span("B")]], [[Span("x", "code")], [Span("y")]]])],
        )

    def test_titulos_y_su_ancla(self):
        self.assertEqual(parse_markdown("### Compilar el .exe"), [Heading(3, "Compilar el .exe")])
        self.assertEqual(heading_anchor("Compilar el .exe"), "compilar-el-exe")
        self.assertEqual(heading_anchor("Ejecutarlo desde el código"), "ejecutarlo-desde-el-código")

    def test_vacio(self):
        self.assertEqual(parse_markdown(""), [])


class TestReadmes(unittest.TestCase):
    def test_no_quedan_marcas_sin_interpretar(self):
        for nombre in ("README.md", "README.en.md"):
            bloques = parse_markdown((RAIZ / nombre).read_text(encoding="utf-8"))
            for trozo in trozos(bloques):
                if trozo.style != "code":
                    for marca in ("**", "`", "](", "|"):
                        self.assertNotIn(marca, trozo.text, nombre)

    def test_los_enlaces_llevan_a_algun_sitio(self):
        for nombre in ("README.md", "README.en.md"):
            bloques = parse_markdown((RAIZ / nombre).read_text(encoding="utf-8"))
            anclas = {f"#{heading_anchor(bloque.text)}" for bloque in bloques if isinstance(bloque, Heading)}
            destinos = {trozo.link for trozo in trozos(bloques) if trozo.link}
            self.assertTrue(destinos)
            for destino in destinos:
                with self.subTest(fichero=nombre, enlace=destino):
                    if destino.startswith("#"):
                        self.assertIn(destino, anclas)
                    elif not destino.startswith("https://"):
                        self.assertTrue((RAIZ / destino.split("#")[0]).exists())

    def test_el_historial_de_versiones_sale_como_lista(self):
        bloques = parse_markdown((RAIZ / "README.md").read_text(encoding="utf-8"))
        inicio = bloques.index(Heading(2, "Historial de versiones"))
        ultima = bloques[inicio + 1]
        self.assertEqual(ultima.marker, BULLET)
        self.assertRegex(plain_text(ultima.spans), r"^\d+\.\d+ \(\d\d-\d\d-\d{4}\): ")


if __name__ == "__main__":
    unittest.main()
