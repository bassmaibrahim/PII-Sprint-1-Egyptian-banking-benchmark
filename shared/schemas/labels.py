"""Single source of truth for entity labels and dialect names.

NOTE: The label set mirrors the sprint brief. The *definitions* of each label
are owned by DPL 2 (taxonomy) and are still pending.
"""
from __future__ import annotations

ENTITY_LABELS: tuple[str, ...] = (
    "NATIONAL_ID", "IBAN", "CARD", "ACCOUNT", "CIF",
    "PHONE", "PERSON", "ADDRESS", "EMAIL", "AMOUNT",
)

DIALECTS: tuple[str, ...] = ("egyptian_arabic", "msa", "english", "franco_arabic")

SPLITS: tuple[str, ...] = ("train", "validation", "test")
