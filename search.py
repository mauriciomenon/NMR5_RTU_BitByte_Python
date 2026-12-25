"""Search of the Localização das UTRs table, as the Rust app (search.rs): the typed text in any column, ignoring case
and accents ("forca" finds "Casa de Força" and the other way round)."""

import unicodedata


def fold(text):
    """Search form of a text: lower case, no accents."""
    return "".join(c for c in unicodedata.normalize("NFKD", text) if not unicodedata.combining(c)).lower()


def matching_rows(rows, text):
    """Indexes of the rows with the (trimmed) text in any cell; every row for an empty text."""
    needle = fold(text.strip())
    return [index for index, row in enumerate(rows) if not needle or any(needle in fold(cell) for cell in row)]
