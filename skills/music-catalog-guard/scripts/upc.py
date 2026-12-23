"""UPC/EAN barcode validation with check-digit verification.

Distributors reject releases whose UPC fails the check digit. This is the
same validation, open and dependency-free.

>>> is_valid_upc("036000291452")
True
>>> is_valid_upc("036000291453")
False
>>> is_valid_ean13("5901234123457")
True
"""


def _check_digit(digits: str) -> int:
    total = 0
    for i, ch in enumerate(reversed(digits)):
        total += int(ch) * (3 if i % 2 == 0 else 1)
    return (10 - total % 10) % 10


def is_valid_upc(code: str) -> bool:
    """UPC-A: 12 digits, last one is the check digit."""
    code = (code or "").strip()
    return len(code) == 12 and (code.isascii() and code.isdecimal()) and _check_digit(code[:-1]) == int(code[-1])


def is_valid_ean13(code: str) -> bool:
    """EAN-13: 13 digits, last one is the check digit."""
    code = (code or "").strip()
    if len(code) != 13 or not (code.isascii() and code.isdecimal()):
        return False
    total = sum(int(ch) * (1 if i % 2 == 0 else 3) for i, ch in enumerate(code[:-1]))
    return (10 - total % 10) % 10 == int(code[-1])
