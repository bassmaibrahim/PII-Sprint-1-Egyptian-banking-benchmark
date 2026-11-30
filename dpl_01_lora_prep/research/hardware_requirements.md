# Hardware requirements (estimates, not measurements)

Model: Qwen2.5-0.5B-Instruct, 494 M parameters [verified: model card]. Estimates from `scripts/estimate_memory.py` (weights + grads + optimizer only; **activations excluded**).

| Setup | Weights | Grads | Optimizer | Subtotal |
|---|---|---|---|---|
| Full FT, fp32 master weights + AdamW | 1.84 GiB | 1.84 | 3.68 | **7.36 GiB** |
| LoRA r=16 all-linear (~8.8 M trainable), fp16 base | 0.95 | 0.03 | 0.07 | **1.05 GiB** |

Add activations (batch 2 x ~400-600 tokens; the 152k-vocab logits alone are hundreds of MB in fp32), CUDA context (~0.3-0.5 GiB) and allocator overhead. **Rule of thumb: keep subtotal < 50-60% of VRAM.**

## Profiles
| GPU | Full FT | LoRA | Config |
|---|---|---|---|
| **T4 16 GB** (free Colab; fp16 only) | *Expected to fit but tight* [Unverified] | Comfortable | defaults: batch 2 x accum 8, checkpointing on, cutoff 1024 |
| L4 24 GB / A100 40-80 GB | Comfortable | Comfortable | batch 8 x accum 2 (notebook `PROFILE="large"`), optionally `bf16` |
| Smaller / shared GPU (<12 GB) | Likely OOM -> `alternatives/full_finetuning_lowmem.yaml` (8-bit AdamW; a *different* experiment) | OK | |

## If Full FT fails
The notebook records `FAILED_RESOURCE_LIMIT` and does **not** substitute another method. Then: restart runtime -> shorten `cutoff_len` (only if max token length allows) -> low-memory alternative (declare it) -> larger GPU. The 1B+ models of DPL 6 cannot be fully fine-tuned on a T4 at all (16 bytes/param => 1.5B ≈ 24 GB before activations), which is exactly why LoRA matters.

## Disk
Full FT checkpoint ≈ 1-2 GB; LoRA adapter tens of MB (measured by the notebook). Colab's disk is ephemeral: save `results/` to Drive. Do not commit `outputs/`.
