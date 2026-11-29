"""Textos que dependen de una cantidad."""

from __future__ import annotations


def count_text(count: int, singular: str, plural: str) -> str:
    """Cantidad con su nombre concordado: `1 partida`, `3 partidas`."""
    return f"{count} {singular if count == 1 else plural}"
