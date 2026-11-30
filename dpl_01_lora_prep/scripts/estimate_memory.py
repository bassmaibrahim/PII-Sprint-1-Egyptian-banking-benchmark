#!/usr/bin/env python3
"""Back-of-envelope training-memory estimate (an ESTIMATE, not a measurement).

Weights/grads/optimizer only; activations are NOT included (they depend on batch, seq length,
gradient checkpointing). Compare the result with free VRAM and leave >=25-35% headroom.
"""
from __future__ import annotations

import argparse


def estimate_gb(n_params: float, mode: str, lora_params: float = 0.0, weight_bytes: int = 4) -> dict[str, float]:
    gb = 1024 ** 3
    if mode == "full":  # fp32 master weights + fp32 grads + AdamW (2 fp32 moments)
        parts = {"weights": n_params * weight_bytes, "grads": n_params * 4, "adam_states": n_params * 8}
    else:  # frozen base in fp16 + trainable LoRA (fp32 weights/grads/Adam)
        parts = {"weights": n_params * 2 + lora_params * 4, "grads": lora_params * 4, "adam_states": lora_params * 8}
    out = {k: v / gb for k, v in parts.items()}
    out["total_excl_activations"] = sum(out.values())
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--params", type=float, required=True, help="total parameters, e.g. 494e6")
    ap.add_argument("--lora-params", type=float, default=8.8e6)
    ap.add_argument("--vram-gb", type=float, default=None)
    args = ap.parse_args()
    for mode in ("full", "lora"):
        est = estimate_gb(args.params, mode, args.lora_params)
        print(f"[{mode:4s}] " + " | ".join(f"{k}={v:.2f} GB" for k, v in est.items()))
        if args.vram_gb:
            print(f"        headroom for activations/CUDA ctx: {args.vram_gb - est['total_excl_activations']:.2f} GB")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
