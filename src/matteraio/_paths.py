from __future__ import annotations

from urllib.parse import quote


def quote_path(value: str) -> str:
    # URL quoting leaves dot segments intact and HTTP clients normalize them.
    if value in ("", ".", ".."):
        raise ValueError("Expected a non-empty path segment other than '.' or '..'.")
    return quote(value, safe="")
