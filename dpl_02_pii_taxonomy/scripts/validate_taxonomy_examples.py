#!/usr/bin/env python3
"""Check every taxonomy example against span rules, per-entity validation rules and coverage targets.

Exit code 1 on any problem. Coverage targets (from the DPL 2 acceptance criteria in the README):
>=5 positives and >=3 hard negatives per entity, positives spanning >=3 dialects.
"""
from __future__ import annotations

import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from shared.data_utils.spans import validate_example  # noqa: E402
from shared.data_utils.validators import (card_valid, egypt_mobile_valid, email_valid,  # noqa: E402
                                          iban_mod97_valid, national_id_errors)
from shared.schemas.labels import ENTITY_LABELS  # noqa: E402

PATH = ROOT / "dpl_02_pii_taxonomy" / "examples" / "examples.jsonl"


def rule_errors(ent: dict, flags: dict) -> list[str]:
    label, text = ent["label"], ent["text"]
    if label == "NATIONAL_ID":
        return national_id_errors(text, allow_unassigned_governorate=True)  # fake IDs use governorate 00
    if label == "IBAN" and not flags.get("checksum_invalid"):
        return [] if iban_mod97_valid(text) else ["IBAN mod-97 checksum fails"]
    if label == "CARD" and not flags.get("checksum_invalid"):
        return [] if card_valid(text) else ["card fails Luhn/length"]
    if label == "PHONE" and not flags.get("landline"):
        return [] if egypt_mobile_valid(text) else ["not a valid Egyptian mobile"]
    if label == "EMAIL":
        return [] if email_valid(text) else ["invalid email"]
    return []


def main() -> int:
    rows = [json.loads(l) for l in PATH.read_text(encoding="utf-8").splitlines() if l.strip()]
    problems = 0
    cov: dict[str, Counter] = defaultdict(Counter)
    dialects: dict[str, set] = defaultdict(set)
    for r in rows:
        errs = validate_example(r)
        for e in r["entities"]:
            errs += [f"{e['label']}: {x}" for x in rule_errors(e, r["flags"])]
        labels_here = {e["label"] for e in r["entities"]}
        if r["category"] == "positive" and r["focus"] not in labels_here:
            errs.append("positive example lacks its focus label")
        if r["category"] == "hard_negative" and r["focus"] in labels_here:
            errs.append("hard negative contains the focus label")
        for x in errs:
            print(f"[{r['id']}] {x}")
        problems += len(errs)
        cov[r["focus"]][r["category"]] += 1
        if r["category"] == "positive":
            dialects[r["focus"]].add(r["dialect"])
    for label in ENTITY_LABELS:
        c = cov[label]
        ok = c["positive"] >= 5 and c["hard_negative"] >= 3 and len(dialects[label]) >= 3
        print(f"{label:12s} positives={c['positive']} hard_negatives={c['hard_negative']} edge={c['edge']} dialects={len(dialects[label])} {'OK' if ok else 'BELOW TARGET'}")
        problems += 0 if ok else 1
    print(f"{len(rows)} examples, {problems} problem(s)")
    return 1 if problems else 0


if __name__ == "__main__":
    raise SystemExit(main())
