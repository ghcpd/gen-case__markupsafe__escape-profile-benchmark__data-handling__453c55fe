import typing as t

# Standard HTML escape entity replacements. The order is significant:
# '&' must be replaced first to prevent double-escaping of entities
# produced by subsequent replacements.
HTML_ESCAPE_TABLE: tuple[tuple[str, str], ...] = (
    ("&", "&amp;"),
    (">", "&gt;"),
    ("<", "&lt;"),
    ("'", "&#39;"),
    ('"', "&quot;"),
)


def _make_escape_inner(
    table: tuple[tuple[str, str], ...] = HTML_ESCAPE_TABLE,
) -> "t.Callable[[str], str]":
    """Create an escape function from a custom replacement table.

    Used by benchmarks to test different escape strategies.

    :param table: Sequence of ``(character, replacement)`` pairs. Order
        matters — earlier pairs are applied first.
    :return: An escape function that applies the given replacements.
    """
    def _escape(s: str, /) -> str:
        for char, replacement in table:
            s = s.replace(char, replacement)
        return s

    return _escape


def _escape_inner(s: str, /) -> str:
    """Replace special HTML characters with their entity equivalents.

    Uses :data:`HTML_ESCAPE_TABLE` for the set of replacements.
    """
    for char, replacement in HTML_ESCAPE_TABLE:
        s = s.replace(char, replacement)
    return s
