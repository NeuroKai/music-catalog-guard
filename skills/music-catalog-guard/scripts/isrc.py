"""ISRC validation and normalization (ISO 3901).

An ISRC is 12 characters: 2-letter country code, 3-character registrant
code, 2-digit year, 5-digit designation code. Hyphens are display only.

>>> is_valid_isrc("BR-XXX-26-00001")
True
>>> is_valid_isrc("brxxx2600001")
True
>>> is_valid_isrc("BR-XXX-26-0001")
False
>>> normalize_isrc("br-xxx-26-00001")
'BRXXX2600001'
"""

import re

_ISRC_RE = re.compile(r"^[A-Z]{2}[A-Z0-9]{3}[0-9]{7}$")


def normalize_isrc(code: str) -> str:
    """Return the canonical 12-character form, or raise ValueError."""
    cleaned = re.sub(r"[\s-]", "", code or "")
    if not cleaned.isascii() or not _ISRC_RE.fullmatch(cleaned.upper()):
        raise ValueError(f"Invalid ISRC: {code!r}")
    return cleaned.upper()


def is_valid_isrc(code: str) -> bool:
    try:
        normalize_isrc(code)
        return True
    except ValueError:
        return False
