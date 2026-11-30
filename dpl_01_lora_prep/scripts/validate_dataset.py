#!/usr/bin/env python3
"""Validate the DPL 1 JSONL files: schema, spans, labels, leakage. Exit code 1 on any problem."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))
sys.path.insert(0, str(REPO_ROOT / "dpl_01_lora_prep" / "data"))

from generate_dataset import check_leakage  # noqa: E402
from shared.data_utils.spans import validate_example  # noqa: E402
from shared.logging.setup import get_logger  # noqa: E402
from shared.schemas.labels import DIALECTS, ENTITY_LABELS  # noqa: E402

LOG = get_logger("validate_dataset")
REQUIRED = {"id": str, "text": str, "entities": list, "dialect": str, "split": str, "template_id": str, "kind": str}


def check_structure(ex: dict) -> list[str]:
    errs = [f"missing/invalid '{k}'" for k, t in REQUIRED.items() if not isinstance(ex.get(k), t)]
    extra = set(ex) - set(REQUIRED)
    if extra:
        errs.append(f"unexpected keys {sorted(extra)}")
    if ex.get("dialect") not in DIALECTS:
        errs.append(f"bad dialect {ex.get('dialect')!r}")
    return errs


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--data-dir", type=Path, default=REPO_ROOT / "dpl_01_lora_prep" / "data")
    ap.add_argument("--schema", type=Path, default=REPO_ROOT / "dpl_01_lora_prep" / "data" / "schemas" / "pii_example.schema.json")
    args = ap.parse_args()

    validator = None
    try:  # optional: full JSON-Schema validation when jsonschema is installed
        import jsonschema
        validator = jsonschema.Draft7Validator(json.loads(args.schema.read_text(encoding="utf-8")))
    except ImportError:
        LOG.warning("jsonschema not installed: using built-in structural checks only")

    splits: dict[str, list[dict]] = {}
    n_err = 0
    for split in ("train", "validation", "test"):
        rows = []
        with (args.data_dir / f"{split}.jsonl").open(encoding="utf-8") as fh:
            for ln, line in enumerate(fh, 1):
                try:
                    ex = json.loads(line)
                except json.JSONDecodeError as exc:
                    LOG.error("%s:%d malformed JSON: %s", split, ln, exc)
                    n_err += 1
                    continue
                errs = check_structure(ex) + validate_example(ex)
                if validator:
                    errs += [e.message for e in validator.iter_errors(ex)]
                if ex.get("split") != split:
                    errs.append("split field mismatch")
                for e in errs:
                    LOG.error("%s:%d %s", split, ln, e)
                n_err += len(errs)
                rows.append(ex)
        splits[split] = rows
        covered = {e["label"] for r in rows for e in r.get("entities", [])}
        missing = set(ENTITY_LABELS) - covered
        if missing:
            LOG.error("%s lacks labels: %s", split, sorted(missing))
            n_err += 1
    leak = check_leakage(splits)
    if not leak["ok"]:
        LOG.error("leakage: %s", leak)
        n_err += 1
    LOG.info("Validation finished: %d problem(s); leakage ok=%s", n_err, leak["ok"])
    return 1 if n_err else 0


if __name__ == "__main__":
    raise SystemExit(main())
