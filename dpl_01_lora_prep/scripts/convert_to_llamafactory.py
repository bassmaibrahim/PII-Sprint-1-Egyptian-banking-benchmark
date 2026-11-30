#!/usr/bin/env python3
"""Convert DPL 1 JSONL splits to LLaMA-Factory *alpaca* format and validate them.

Output (in ``data/llamafactory/``): train_alpaca.json, validation_alpaca.json,
test_alpaca.json, dataset_info.json.
Each record: {"instruction", "input", "output"}; ``output`` is a JSON string
``{"entities": [{"text","start","end","label"}, ...]}`` ordered by ``start``.
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import defaultdict
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))

from shared.data_utils.spans import validate_example  # noqa: E402
from shared.logging.setup import get_logger  # noqa: E402
from shared.schemas.labels import ENTITY_LABELS  # noqa: E402

LOG = get_logger("convert_to_llamafactory")
DATA_DIR = REPO_ROOT / "dpl_01_lora_prep" / "data"

INSTRUCTION = (
    "Extract all PII entities from the Egyptian banking message below. "
    f"Allowed labels: {', '.join(ENTITY_LABELS)}. "
    'Return ONLY valid JSON of the form {"entities": [{"text": ..., "start": ..., "end": ..., "label": ...}]}. '
    "`start` is the zero-based character offset of the entity in the input text and `end` is exclusive. "
    "List entities ordered by `start`. If there is no PII return {\"entities\": []}. "
    "Do not extract unlabeled numbers such as tracking numbers, voucher numbers, dates, branch codes or percentages."
)

DATASET_NAMES = {"train": "egy_pii_train", "validation": "egy_pii_val", "test": "egy_pii_test"}


def build_output(entities: list[dict]) -> str:
    """Serialise gold entities as the target JSON string."""
    ordered = sorted(entities, key=lambda e: (e["start"], e["end"]))
    payload = {"entities": [{"text": e["text"], "start": e["start"], "end": e["end"], "label": e["label"]}
                            for e in ordered]}
    return json.dumps(payload, ensure_ascii=False)


def load_jsonl(path: Path) -> list[dict]:
    with path.open(encoding="utf-8") as fh:
        return [json.loads(line) for line in fh if line.strip()]


def validate_record(example: dict, record: dict) -> list[str]:
    """Round-trip check: the target JSON must parse and spans must match the input."""
    errors = validate_example(example)
    try:
        parsed = json.loads(record["output"])
    except json.JSONDecodeError as exc:
        return errors + [f"malformed output JSON: {exc}"]
    if set(parsed) != {"entities"}:
        errors.append("output must have exactly the key 'entities'")
    errors += [f"output span: {e}" for e in validate_example({"text": record["input"], "entities": parsed["entities"]})]
    return errors


def label_consistency_warnings(all_examples: list[dict]) -> list[str]:
    """Warn if the same surface string is annotated with different labels."""
    seen: dict[str, set[str]] = defaultdict(set)
    for ex in all_examples:
        for e in ex["entities"]:
            seen[e["text"]].add(e["label"])
    return [f"{t!r} labelled as {sorted(l)}" for t, l in seen.items() if len(l) > 1]


def convert(data_dir: Path, out_dir: Path) -> dict[str, int]:
    out_dir.mkdir(parents=True, exist_ok=True)
    counts: dict[str, int] = {}
    everything: list[dict] = []
    for split, ds_name in DATASET_NAMES.items():
        examples = load_jsonl(data_dir / f"{split}.jsonl")
        records = []
        for ex in examples:
            rec = {"instruction": INSTRUCTION, "input": ex["text"], "output": build_output(ex["entities"])}
            errors = validate_record(ex, rec)
            if errors:
                raise ValueError(f"{ex['id']}: {errors}")
            records.append(rec)
        everything += examples
        counts[split] = len(records)
        (out_dir / f"{split}_alpaca.json").write_text(
            json.dumps(records, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    info = {name: {"file_name": f"{split}_alpaca.json",
                   "columns": {"prompt": "instruction", "query": "input", "response": "output"}}
            for split, name in DATASET_NAMES.items()}
    (out_dir / "dataset_info.json").write_text(json.dumps(info, indent=2) + "\n", encoding="utf-8")
    for w in label_consistency_warnings(everything):
        LOG.warning("label consistency: %s", w)
    return counts


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--data-dir", type=Path, default=DATA_DIR)
    ap.add_argument("--out-dir", type=Path, default=DATA_DIR / "llamafactory")
    args = ap.parse_args()
    counts = convert(args.data_dir, args.out_dir)
    LOG.info("Converted %s -> %s", counts, args.out_dir)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
