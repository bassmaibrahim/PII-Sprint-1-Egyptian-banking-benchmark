#!/usr/bin/env python3
"""Count total / trainable parameters and on-disk size.

  --mode base : total params of the base model (trainable = total, which is what full FT updates)
  --mode lora : load base + adapter with trainable adapter weights; report trainable (adapter) vs total
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path


def dir_size_mb(path: str | None) -> float | None:
    if not path or not Path(path).exists():
        return None
    return round(sum(f.stat().st_size for f in Path(path).rglob("*") if f.is_file()) / 2**20, 1)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--model", required=True)
    ap.add_argument("--mode", choices=["base", "lora"], required=True)
    ap.add_argument("--adapter", default=None)
    ap.add_argument("--artifact-dir", default=None, help="saved checkpoint/adapter dir for size on disk")
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args()

    import torch
    from transformers import AutoModelForCausalLM

    model = AutoModelForCausalLM.from_pretrained(args.model, torch_dtype=torch.float32)
    base_total = sum(p.numel() for p in model.parameters())
    if args.mode == "lora":
        from peft import PeftModel
        model = PeftModel.from_pretrained(model, args.adapter, is_trainable=True)
    total = sum(p.numel() for p in model.parameters())
    trainable = sum(p.numel() for p in model.parameters() if p.requires_grad)
    if args.mode == "base":
        trainable = total  # full fine-tuning updates every parameter (tied embeddings counted once)
    info = {"mode": args.mode, "base_total_params": base_total, "total_params": total,
            "trainable_params": trainable, "trainable_pct": round(100 * trainable / total, 4),
            "artifact_size_mb": dir_size_mb(args.artifact_dir)}
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(info, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(info, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
