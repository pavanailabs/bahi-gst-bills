"""GSTIN structure: 2-digit state, 10-character PAN, entity, 'Z', check character."""

import re

ALPHABET = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"
PATTERN = re.compile(r"^\d{2}[A-Z]{5}\d{4}[A-Z][1-9A-Z]Z[0-9A-Z]$")


def check_char(first14: str) -> str:
    """Modulus-36 check character over the first 14 characters."""
    if len(first14) != 14:
        raise ValueError("need exactly 14 characters")
    total = 0
    for i, ch in enumerate(first14):
        product = ALPHABET.index(ch) * (1 if i % 2 == 0 else 2)
        total += product // 36 + product % 36
    return ALPHABET[(36 - total % 36) % 36]


def well_formed(value: str) -> bool:
    return bool(PATTERN.match(value or ""))


def valid(value: str) -> bool:
    return well_formed(value) and check_char(value[:14]) == value[14]
