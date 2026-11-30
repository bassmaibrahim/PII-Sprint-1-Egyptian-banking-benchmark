"""Span-level evaluation for PII extraction (shared by DPL 1, 4, 6, 7).

Two matching modes are reported:
  * ``exact``: (label, start, end) must match -> strict span match.
  * ``text``:  (label, entity text) multiset match, offsets ignored -> lenient,
    useful because LLMs are notoriously bad at counting character offsets.
Precision/recall/F1 are micro-averaged over entities. Invalid JSON => the
example contributes zero predictions (all gold entities become false negatives).
"""
from __future__ import annotations

import json
import re
from collections import Counter
from typing import Any

from shared.data_utils.spans import validate_entity
from shared.schemas.labels import ENTITY_LABELS

_FENCE_RE = re.compile(r"```(?:json)?\s*(.*?)```", re.DOTALL | re.IGNORECASE)


def _schema_ok(obj: Any) -> bool:
    return (isinstance(obj, dict) and isinstance(obj.get("entities"), list)
            and all(isinstance(e, dict) for e in obj["entities"]))


def parse_prediction(raw: str, lenient: bool = True) -> tuple[list[dict[str, Any]] | None, bool]:
    """Parse model output.

    Returns ``(entities_or_None, strict_ok)``. ``strict_ok`` is True when the whole
    output (stripped) is a JSON object of the expected shape. With ``lenient`` the
    parser additionally strips markdown fences / surrounding prose and parses the
    first balanced JSON object, so a fenced-but-correct answer still gets scored.
    """
    raw = (raw or "").strip()
    try:
        obj = json.loads(raw)
        if _schema_ok(obj):
            return obj["entities"], True
    except json.JSONDecodeError:
        pass
    if not lenient:
        return None, False
    candidates = [m.group(1).strip() for m in _FENCE_RE.finditer(raw)]
    start = raw.find("{")
    if start != -1:
        depth, in_str, esc = 0, False, False
        for i in range(start, len(raw)):
            ch = raw[i]
            if in_str:
                if esc:
                    esc = False
                elif ch == "\\":
                    esc = True
                elif ch == '"':
                    in_str = False
            elif ch == '"':
                in_str = True
            elif ch == "{":
                depth += 1
            elif ch == "}":
                depth -= 1
                if depth == 0:
                    candidates.append(raw[start:i + 1])
                    break
    for cand in candidates:
        try:
            obj = json.loads(cand)
        except json.JSONDecodeError:
            continue
        if _schema_ok(obj):
            return obj["entities"], False
    return None, False


def _prf(tp: int, fp: int, fn: int) -> dict[str, float | int]:
    p = tp / (tp + fp) if tp + fp else 0.0
    r = tp / (tp + fn) if tp + fn else 0.0
    f = 2 * p * r / (p + r) if p + r else 0.0
    return {"precision": p, "recall": r, "f1": f, "tp": tp, "fp": fp, "fn": fn}


def _key(ent: dict[str, Any], mode: str) -> tuple:
    if mode == "exact":
        return (ent.get("label"), ent.get("start"), ent.get("end"))
    return (ent.get("label"), ent.get("text"))


def _counts(gold: list[dict], pred: list[dict], mode: str) -> dict[str, Counter]:
    """Per-label TP/FP/FN counters for one example."""
    g = Counter(_key(e, mode) for e in gold)
    p = Counter(_key(e, mode) for e in pred)
    tp = g & p
    fp = p - g
    fn = g - p
    out: dict[str, Counter] = {"tp": Counter(), "fp": Counter(), "fn": Counter()}
    for name, c in (("tp", tp), ("fp", fp), ("fn", fn)):
        for k, n in c.items():
            out[name][k[0]] += n
    return out


def _aggregate(per_example: list[dict[str, Counter]]) -> dict[str, Any]:
    tot = {n: Counter() for n in ("tp", "fp", "fn")}
    for ex in per_example:
        for n in tot:
            tot[n].update(ex[n])
    labels = sorted(set(tot["tp"]) | set(tot["fp"]) | set(tot["fn"]) | set(ENTITY_LABELS))
    per_label = {l: _prf(tot["tp"][l], tot["fp"][l], tot["fn"][l]) for l in labels}
    micro = _prf(sum(tot["tp"].values()), sum(tot["fp"].values()), sum(tot["fn"].values()))
    return {"micro": micro, "per_entity": per_label}


def evaluate(examples: list[dict[str, Any]], raw_outputs: list[str]) -> dict[str, Any]:
    """Evaluate raw model outputs against gold examples.

    ``examples`` need ``text``, ``entities`` and ``dialect``.
    """
    if len(examples) != len(raw_outputs):
        raise ValueError("examples and raw_outputs must have the same length")
    n = len(examples)
    strict_ok = lenient_ok = 0
    pred_total = pred_valid = 0
    exact_all: list[dict[str, Counter]] = []
    text_all: list[dict[str, Counter]] = []
    by_dialect: dict[str, dict[str, list]] = {}
    exact_example_match = 0

    for ex, raw in zip(examples, raw_outputs):
        ents, strict = parse_prediction(raw, lenient=True)
        strict_ok += int(strict)
        lenient_ok += int(ents is not None)
        ents = ents or []
        for e in ents:
            pred_total += 1
            pred_valid += int(not validate_entity(ex["text"], e))
        ce = _counts(ex["entities"], ents, "exact")
        ct = _counts(ex["entities"], ents, "text")
        exact_all.append(ce)
        text_all.append(ct)
        exact_example_match += int(sum(ce["fp"].values()) == 0 and sum(ce["fn"].values()) == 0)
        d = by_dialect.setdefault(ex.get("dialect", "unknown"), {"exact": [], "text": []})
        d["exact"].append(ce)
        d["text"].append(ct)

    return {
        "n_examples": n,
        "invalid_json_rate_strict": 1 - strict_ok / n if n else None,
        "invalid_json_rate_lenient": 1 - lenient_ok / n if n else None,
        "span_validity_rate": pred_valid / pred_total if pred_total else None,
        "n_predicted_entities": pred_total,
        "example_exact_match_rate": exact_example_match / n if n else None,
        "exact": _aggregate(exact_all),
        "text": _aggregate(text_all),
        "per_dialect": {
            dname: {"n_examples": len(v["exact"]),
                    "exact": _aggregate(v["exact"])["micro"],
                    "text": _aggregate(v["text"])["micro"]}
            for dname, v in sorted(by_dialect.items())
        },
    }
