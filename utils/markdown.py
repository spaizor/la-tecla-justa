"""Interpreta el Markdown del README en bloques listos para pintar.

No es un Markdown completo, solo lo que usa el README: titulos, parrafos, listas
de un nivel, tablas, bloques de codigo, enlaces, imagenes, negrita, cursiva y
codigo. Lo que no conoce lo deja como texto normal.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

BULLET = "•"

HEADING = re.compile(r"(#{1,6})\s+(.+)")
LIST_ITEM = re.compile(r"(?:[-*]|(\d+\.))\s+(.+)")
# La linea de guiones que separa la cabecera de una tabla de sus filas.
TABLE_RULE = re.compile(r"\|[\s:|-]+\|")
# El codigo va primero: dentro de el, los asteriscos y corchetes son texto.
INLINE = re.compile(
    r"`(?P<code>[^`]+)`"
    r"|(?P<image>!?)\[(?P<label>[^\]]+)\]\((?P<target>[^)]+)\)"
    r"|\*\*(?P<bold>.+?)\*\*"
    r"|\*(?P<italic>[^*\s][^*]*)\*"
)


@dataclass(frozen=True)
class Span:
    """Trozo de texto con un solo estilo: `bold`, `italic`, `code` o ninguno."""

    text: str
    style: str = ""
    link: str = ""


@dataclass(frozen=True)
class Heading:
    level: int
    text: str


@dataclass(frozen=True)
class Paragraph:
    """Parrafo o, si lleva `marker` (la vineta o el numero), elemento de una lista."""

    spans: list[Span]
    marker: str = ""


@dataclass(frozen=True)
class Code:
    text: str


@dataclass(frozen=True)
class Table:
    """Filas de celdas. La primera es la cabecera."""

    rows: list[list[list[Span]]]


Block = Heading | Paragraph | Code | Table


def parse_inline(text: str, style: str = "", link: str = "") -> list[Span]:
    """Separa una linea en trozos segun su estilo. El de dentro manda."""
    spans = []
    position = 0
    for match in INLINE.finditer(text):
        if match.start() > position:
            spans.append(Span(text[position : match.start()], style, link))
        position = match.end()
        if match["code"]:
            spans.append(Span(match["code"], "code", link))
        elif match["label"]:
            # Una imagen se queda en su descripcion, enlazada al fichero.
            label = f"Imagen: {match['label']}" if match["image"] else match["label"]
            spans.extend(parse_inline(label, style, match["target"]))
        elif match["bold"]:
            spans.extend(parse_inline(match["bold"], "bold", link))
        else:
            spans.extend(parse_inline(match["italic"], "italic", link))
    if position < len(text):
        spans.append(Span(text[position:], style, link))
    return spans


def plain_text(spans: list[Span]) -> str:
    """El texto de unos trozos, sin estilos."""
    return "".join(span.text for span in spans)


def heading_anchor(text: str) -> str:
    """Ancla que le pone GitHub a un titulo, que es la que usan los enlaces `#...`."""
    return re.sub(r"[^\w\- ]", "", text.lower()).replace(" ", "-")


def parse_markdown(source: str) -> list[Block]:
    """Convierte el texto de un fichero Markdown en su lista de bloques."""
    blocks: list[Block] = []
    # El parrafo a medias: en el fichero va partido en varias lineas.
    pending: list[str] = []
    marker = ""

    def close_paragraph() -> None:
        nonlocal marker
        if pending:
            blocks.append(Paragraph(parse_inline(" ".join(pending)), marker))
            pending.clear()
        marker = ""

    lines = iter(source.splitlines())
    for raw_line in lines:
        line = raw_line.strip()
        if line.startswith("```"):
            close_paragraph()
            code = []
            for code_line in lines:
                if code_line.strip().startswith("```"):
                    break
                code.append(code_line)
            blocks.append(Code("\n".join(code)))
        elif not line:
            close_paragraph()
        elif heading := HEADING.fullmatch(line):
            close_paragraph()
            blocks.append(Heading(len(heading[1]), plain_text(parse_inline(heading[2]))))
        elif line.startswith("|") and line.endswith("|"):
            close_paragraph()
            if TABLE_RULE.fullmatch(line):
                continue
            row = [parse_inline(cell.strip()) for cell in line.strip("|").split("|")]
            # Dos tablas siempre llevan algo en medio, asi que seguidas son la misma.
            if blocks and isinstance(blocks[-1], Table):
                blocks[-1].rows.append(row)
            else:
                blocks.append(Table([row]))
        elif item := LIST_ITEM.fullmatch(line):
            close_paragraph()
            marker = item[1] or BULLET
            pending.append(item[2])
        else:
            pending.append(line)
    close_paragraph()
    return blocks
