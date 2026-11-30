#!/usr/bin/env python3
"""Score a predictions JSONL (from run_inference.py) -> metrics.json + per-entity/per-dialect CSVs."""
from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))
from shared.logging.setup import get_logger  # noqa: E402
from shared.metrics.span_metrics import evaluate  # noqa: E402

LOG = get_logger("evaluate")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--predictions", type=Path, required=True)
    ap.add_argument("--out-dir", type=Path, required=True)
    args = ap.parse_args()

    rows = [json.loads(l) for l in args.predictions.read_text(encoding="utf-8").splitlines() if l.strip()]
    examples = [{"text": r["text"], "entities": r["gold"], "dialect": r["dialect"]} for r in rows]
    metrics = evaluate(examples, [r["raw_output"] for r in rows])
    info_path = args.predictions.with_name(args.predictions.stem + "_info.json")
    if info_path.exists():
        metrics["inference"] = json.loads(info_path.read_text(encoding="utf-8"))

    args.out_dir.mkdir(parents=True, exist_ok=True)
    (args.out_dir / "metrics.json").write_text(json.dumps(metrics, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    with (args.out_dir / "per_entity.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["label", "mode", "precision", "recall", "f1", "tp", "fp", "fn"])
        for mode in ("exact", "text"):
            for label, m in metrics[mode]["per_entity"].items():
                w.writerow([label, mode, *(round(m[k], 4) if isinstance(m[k], float) else m[k]
                                           for k in ("precision", "recall", "f1", "tp", "fp", "fn"))])
    with (args.out_dir / "per_dialect.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["dialect", "n_examples", "mode", "precision", "recall", "f1"])
        for d, v in metrics["per_dialect"].items():
            for mode in ("exact", "text"):
                w.writerow([d, v["n_examples"], mode, *(round(v[mode][k], 4) for k in ("precision", "recall", "f1"))])
    LOG.info("exact F1=%.3f | text F1=%.3f | invalid JSON (lenient)=%.3f", metrics["exact"]["micro"]["f1"],
             metrics["text"]["micro"]["f1"], metrics["invalid_json_rate_lenient"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
