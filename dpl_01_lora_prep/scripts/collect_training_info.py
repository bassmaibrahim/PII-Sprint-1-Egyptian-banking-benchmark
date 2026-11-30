#!/usr/bin/env python3
"""Collect training summary (runtime, losses, checkpoint size) from a LLaMA-Factory output dir."""
from __future__ import annotations

import argparse
import json
from pathlib import Path


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--output-dir", type=Path, required=True, help="LLaMA-Factory output_dir of the run")
    ap.add_argument("--out", type=Path, required=True, help="training_summary.json to write")
    args = ap.parse_args()

    summary: dict = {"output_dir": str(args.output_dir), "found": args.output_dir.exists()}
    if args.output_dir.exists():
        res = args.output_dir / "all_results.json"
        if res.exists():
            r = json.loads(res.read_text(encoding="utf-8"))
            summary.update({k: r.get(k) for k in ("train_runtime", "train_loss", "epoch", "eval_loss",
                                                  "train_samples_per_second")})
        state = args.output_dir / "trainer_state.json"
        if state.exists():
            hist = json.loads(state.read_text(encoding="utf-8")).get("log_history", [])
            summary["train_loss_curve"] = [[h["step"], h["loss"]] for h in hist if "loss" in h]
            summary["eval_loss_curve"] = [[h["step"], h["eval_loss"]] for h in hist if "eval_loss" in h]
        weights = [f for f in args.output_dir.glob("*") if f.suffix in (".safetensors", ".bin")]
        summary["saved_weights_mb"] = round(sum(f.stat().st_size for f in weights) / 2**20, 1)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in summary.items() if "curve" not in k}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
