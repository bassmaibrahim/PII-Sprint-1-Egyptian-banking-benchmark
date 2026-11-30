"""Checksum helpers (Luhn) used by the synthetic generator and later by DPL 4."""
from __future__ import annotations


def luhn_check_digit(payload: str) -> str:
    """Return the Luhn check digit for a digit string (without check digit)."""
    if not payload.isdigit():
        raise ValueError("payload must contain digits only")
    total = 0
    for i, ch in enumerate(reversed(payload)):
        d = int(ch)
        if i % 2 == 0:  # digit next to the check digit is doubled
            d *= 2
            if d > 9:
                d -= 9
        total += d
    return str((10 - total % 10) % 10)


def luhn_valid(number: str) -> bool:
    """True if a digit string passes the Luhn checksum."""
    digits = number.replace(" ", "").replace("-", "")
    if not digits.isdigit() or len(digits) < 2:
        return False
    return luhn_check_digit(digits[:-1]) == digits[-1]
