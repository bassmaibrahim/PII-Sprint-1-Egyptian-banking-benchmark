#!/usr/bin/env python3
"""Greedy inference on the test split with the base model, a full fine-tune, or base+LoRA adapter.

All three systems use the SAME prompt builder and decoding settings (fair comparison).
Prompt = chat template of the tokenizer applied to a single user turn: ``instruction + "\\n" + input``
(this mirrors LLaMA-Factory's alpaca->chat conversion; verify with --print-prompt, see docs).
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))
from shared.logging.setup import get_logger  # noqa: E402

LOG = get_logger("run_inference")


def build_messages(instruction: str, text: str) -> list[dict[str, str]]:
    return [{"role": "user", "content": f"{instruction}\n{text}"}]


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--model", required=True, help="base model id/path, or full fine-tuned checkpoint dir")
    ap.add_argument("--adapter", default=None, help="LoRA adapter dir (applied on top of --model)")
    ap.add_argument("--data", type=Path, default=REPO_ROOT / "dpl_01_lora_prep/data/llamafactory/test_alpaca.json")
    ap.add_argument("--gold", type=Path, default=REPO_ROOT / "dpl_01_lora_prep/data/test.jsonl")
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--batch-size", type=int, default=8)
    ap.add_argument("--max-new-tokens", type=int, default=512)
    ap.add_argument("--limit", type=int, default=None)
    ap.add_argument("--latency-probe", type=int, default=16, help="# examples re-run at batch size 1 for latency")
    ap.add_argument("--print-prompt", action="store_true")
    ap.add_argument("--seed", type=int, default=42)
    args = ap.parse_args()

    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer, set_seed

    set_seed(args.seed)
    records = json.loads(args.data.read_text(encoding="utf-8"))
    gold = [json.loads(l) for l in args.gold.read_text(encoding="utf-8").splitlines() if l.strip()]
    if args.limit:
        records, gold = records[: args.limit], gold[: args.limit]
    assert len(records) == len(gold)

    device = "cuda" if torch.cuda.is_available() else "cpu"
    dtype = torch.float16 if device == "cuda" else torch.float32
    tok = AutoTokenizer.from_pretrained(args.model if not args.adapter else args.model, padding_side="left")
    if tok.pad_token is None:
        tok.pad_token = tok.eos_token
    model = AutoModelForCausalLM.from_pretrained(args.model, torch_dtype=dtype).to(device)
    if args.adapter:
        from peft import PeftModel
        model = PeftModel.from_pretrained(model, args.adapter).to(device)
    model.eval()

    def prompts(batch):
        return [tok.apply_chat_template(build_messages(r["instruction"], r["input"]), tokenize=False,
                                        add_generation_prompt=True) for r in batch]

    if args.print_prompt:
        print(prompts(records[:1])[0])

    def generate(batch):
        enc = tok(prompts(batch), return_tensors="pt", padding=True).to(device)
        with torch.no_grad():
            out = model.generate(**enc, max_new_tokens=args.max_new_tokens, do_sample=False,
                                 pad_token_id=tok.pad_token_id)
        return tok.batch_decode(out[:, enc["input_ids"].shape[1]:], skip_special_tokens=True)

    if device == "cuda":
        torch.cuda.reset_peak_memory_stats()
    rows, t_total = [], 0.0
    for i in range(0, len(records), args.batch_size):
        batch = records[i:i + args.batch_size]
        t0 = time.perf_counter()
        outs = generate(batch)
        if device == "cuda":
            torch.cuda.synchronize()
        dt = time.perf_counter() - t0
        t_total += dt
        for r, g, o in zip(batch, gold[i:i + args.batch_size], outs):
            rows.append({"id": g["id"], "dialect": g["dialect"], "text": g["text"], "gold": g["entities"],
                         "raw_output": o, "amortized_latency_s": dt / len(batch)})
        LOG.info("%d/%d", min(i + args.batch_size, len(records)), len(records))

    probe = []
    for r in records[: args.latency_probe]:
        t0 = time.perf_counter()
        generate([r])
        if device == "cuda":
            torch.cuda.synchronize()
        probe.append(time.perf_counter() - t0)

    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("w", encoding="utf-8") as fh:
        for r in rows:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")
    info = {"model": args.model, "adapter": args.adapter, "n_examples": len(rows), "device": device,
            "dtype": str(dtype), "batch_size": args.batch_size, "max_new_tokens": args.max_new_tokens,
            "mean_amortized_latency_s": t_total / max(1, len(rows)),
            "mean_latency_batch1_s": sum(probe) / len(probe) if probe else None,
            "peak_inference_gpu_memory_mib": (torch.cuda.max_memory_allocated() / 2**20) if device == "cuda" else None}
    args.out.with_name(args.out.stem + "_info.json").write_text(json.dumps(info, indent=2) + "\n", encoding="utf-8")
    LOG.info("Wrote %s", args.out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
