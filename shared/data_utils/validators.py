"""Machine-checkable validation rules for Egyptian banking identifiers (DPL 2).

Evidence level of each rule is stated in its docstring:
  [verified]   -> checked against public sources during DPL 2 drafting (URLs in
                  dpl_02_pii_taxonomy/taxonomy/entities.md)
  [unverified] -> a convenience rule NOT confirmed by an authoritative source
These are *validation aids* (used by examples, regex baselines, generators). Whether a failing
checksum should stop something from being labelled PII is an annotation-policy decision (see
dpl_02_pii_taxonomy/taxonomy/open_questions.md).
"""
from __future__ import annotations

import datetime as _dt
import re

from shared.data_utils.checksums import luhn_valid
from shared.data_utils.spans import to_ascii_digits

_SEPARATORS = re.compile(r"[\s\-]")


def _clean_digits(value: str) -> str:
    """Normalise Arabic-Indic digits and strip spaces/hyphens."""
    return _SEPARATORS.sub("", to_ascii_digits(value))


# ----------------------------------------------------------------------------- IBAN
def iban_check_digits(bban: str, country: str = "EG") -> str:
    """Compute ISO 13616 check digits (mod 97-10) for a country code + BBAN. [verified: ISO 13616 scheme]"""
    rearranged = (bban + country + "00").upper()
    numeric = "".join(str(int(ch, 36)) for ch in rearranged)
    return f"{98 - int(numeric) % 97:02d}"


def iban_mod97_valid(value: str) -> bool:
    """True if the string is an Egyptian IBAN with a correct mod-97 checksum. [verified: 29 chars = EG + 2 check + 4 bank + 4 branch + 17 account]"""
    s = re.sub(r"\s", "", value).upper()
    if not re.fullmatch(r"EG\d{27}", s):
        return False
    numeric = "".join(str(int(ch, 36)) for ch in s[4:] + s[:4])
    return int(numeric) % 97 == 1


def make_iban(bank: str, branch: str, account: str) -> str:
    """Build a structurally valid Egyptian IBAN (for FAKE examples only)."""
    bban = f"{bank}{branch}{account}"
    if len(bban) != 25 or not bban.isdigit():
        raise ValueError("bank(4)+branch(4)+account(17) must be 25 digits")
    return f"EG{iban_check_digits(bban)}{bban}"


# ----------------------------------------------------------------------------- Card
def card_valid(value: str) -> bool:
    """13-19 digits (spaces/hyphens allowed) and Luhn-valid. [Luhn: standard; length range: general PAN practice, unverified for Egypt]"""
    d = _clean_digits(value)
    return d.isdigit() and 13 <= len(d) <= 19 and luhn_valid(d)


# ----------------------------------------------------------------------------- National ID
def national_id_errors(value: str, allow_unassigned_governorate: bool = False) -> list[str]:
    """Structural errors of an Egyptian national number (empty list = structurally valid).

    [verified] 14 digits: century (2 = 1900-1999, 3 = 2000-2099), YYMMDD, 2-digit governorate, 4-digit serial.
    [unverified] governorate range 01-88 (one third-party library; no official list consulted).
    [NOT checked] the final digit: sources conflict (Wikipedia calls it optional; some libraries apply Luhn
    over the first 13 digits; one claims a private algorithm). See open question OQ-02.
    """
    d = _clean_digits(value)
    if not d.isdigit() or len(d) != 14:
        return ["must be 14 digits"]
    errs: list[str] = []
    if d[0] not in "23":
        errs.append("century digit must be 2 or 3")
    else:
        year = (1900 if d[0] == "2" else 2000) + int(d[1:3])
        try:
            _dt.date(year, int(d[3:5]), int(d[5:7]))
        except ValueError:
            errs.append("invalid birth date")
    gov = int(d[7:9])
    if not allow_unassigned_governorate and not (1 <= gov <= 88):
        errs.append("governorate code outside 01-88")
    return errs


def national_id_gender(value: str) -> str | None:
    """'male' if the 13th digit is odd, 'female' if even. [verified in public documentation of the format]"""
    d = _clean_digits(value)
    if len(d) != 14 or not d.isdigit():
        return None
    return "male" if int(d[12]) % 2 else "female"


# ----------------------------------------------------------------------------- Phone
_MOBILE_RE = re.compile(r"^(?:\+20|0020|0)?1[0125]\d{8}$")


def egypt_mobile_valid(value: str) -> bool:
    """Egyptian mobile: operator prefix 10/11/12/15 + 8 digits; forms 01x..., +201x..., 00201x... [verified: prefixes and lengths]."""
    s = re.sub(r"[\s\-()]", "", to_ascii_digits(value))
    if s.startswith("+"):
        s = "+" + re.sub(r"\D", "", s[1:])
    if s.startswith("+20") or s.startswith("0020"):
        return bool(_MOBILE_RE.match(s))
    return bool(re.fullmatch(r"01[0125]\d{8}", s))


# ----------------------------------------------------------------------------- Email
_EMAIL_RE = re.compile(r"^[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}$")


def email_valid(value: str) -> bool:
    """Pragmatic email check (not RFC 5322 complete)."""
    return bool(_EMAIL_RE.match(value))
