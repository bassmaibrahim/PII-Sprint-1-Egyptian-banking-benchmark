"""Span validation utilities.

Offset convention (project-wide, see docs/data_conventions.md):
  * zero-based offsets, ``end`` exclusive
  * offsets count Unicode code points of the exact original string
    (Python ``str`` indexing) - not UTF-8 bytes, not UTF-16 units.
"""
from __future__ import annotations

from typing import Any, Iterable

from shared.schemas.labels import ENTITY_LABELS

_TO_INDIC = str.maketrans("0123456789", "٠١٢٣٤٥٦٧٨٩")
_TO_ASCII = str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789")


def to_arabic_indic(s: str) -> str:
    """Convert ASCII digits to Arabic-Indic digits (U+0660..U+0669)."""
    return s.translate(_TO_INDIC)


def to_ascii_digits(s: str) -> str:
    """Convert Arabic-Indic digits to ASCII digits."""
    return s.translate(_TO_ASCII)


def validate_entity(text: str, entity: dict[str, Any]) -> list[str]:
    """Return a list of error strings (empty list means valid)."""
    missing = [k for k in ("start", "end", "label", "text") if k not in entity]
    if missing:
        return [f"missing key '{k}'" for k in missing]
    start, end, label, ent_text = entity["start"], entity["end"], entity["label"], entity["text"]
    if (isinstance(start, bool) or isinstance(end, bool)
            or not isinstance(start, int) or not isinstance(end, int)):
        return ["start/end must be integers"]
    errors: list[str] = []
    if label not in ENTITY_LABELS:
        errors.append(f"unknown label '{label}'")
    if not (0 <= start < end <= len(text)):
        errors.append(f"offsets out of range: start={start}, end={end}, len={len(text)}")
        return errors
    if text[start:end] != ent_text:
        errors.append(f"text mismatch: text[{start}:{end}]={text[start:end]!r} != {ent_text!r}")
    return errors


def find_overlaps(entities: Iterable[dict[str, Any]]) -> list[tuple[int, int]]:
    """Return index pairs of overlapping entities."""
    ents = sorted(enumerate(entities), key=lambda p: (p[1]["start"], p[1]["end"]))
    return [(i, j) for (i, a), (j, b) in zip(ents, ents[1:]) if b["start"] < a["end"]]


def validate_example(example: dict[str, Any]) -> list[str]:
    """Validate one dataset example: spans, labels, overlaps."""
    text = example.get("text")
    if not isinstance(text, str) or not text:
        return ["'text' must be a non-empty string"]
    entities = example.get("entities")
    if not isinstance(entities, list):
        return ["'entities' must be a list"]
    errors: list[str] = []
    for idx, ent in enumerate(entities):
        errors.extend(f"entity[{idx}]: {e}" for e in validate_entity(text, ent))
    if not errors and find_overlaps(entities):
        errors.append("overlapping entities")
    return errors
