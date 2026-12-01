#!/usr/bin/env python3
"""Generate reports/training_results.md from REAL experiment outputs in results/.

Anything missing is printed as NOT_RUN - nothing is ever invented. Observations are rule-based
statements computed from the numbers (e.g. 'LoRA F1 is X points below full').
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
SYSTEMS = [("base", "Base Model"), ("full", "Full Fine-tuning"), ("lora", "LoRA")]
NA = "NOT_RUN"


def _load(path: Path) -> dict | None:
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else None


def _fmt(v, nd: int = 3, suffix: str = "") -> str:
    if v is None:
        return NA
    return f"{v:.{nd}f}{suffix}" if isinstance(v, float) else f"{v:,}{suffix}"


def collect(results_dir: Path) -> dict[str, dict]:
    out = {}
    for key, _ in SYSTEMS:
        d = results_dir / key
        out[key] = {"metrics": _load(d / "metrics.json"), "status": _load(d / "run_status.json"),
                    "train": _load(d / "training_summary.json"), "params": _load(d / "param_counts.json")}
    return out


def table(data: dict[str, dict]) -> str:
    def m(k, path):
        cur = data[k]["metrics"]
        for p in path:
            cur = None if cur is None else cur.get(p)
        return cur

    rows = [
        ("Precision (exact span)", lambda k: _fmt(m(k, ["exact", "micro", "precision"]))),
        ("Recall (exact span)", lambda k: _fmt(m(k, ["exact", "micro", "recall"]))),
        ("F1 (exact span)", lambda k: _fmt(m(k, ["exact", "micro", "f1"]))),
        ("F1 (text match, offsets ignored)", lambda k: _fmt(m(k, ["text", "micro", "f1"]))),
        ("Whole-example exact match", lambda k: _fmt(m(k, ["example_exact_match_rate"]))),
        ("Invalid JSON rate (strict)", lambda k: _fmt(m(k, ["invalid_json_rate_strict"]))),
        ("Invalid JSON rate (lenient)", lambda k: _fmt(m(k, ["invalid_json_rate_lenient"]))),
        ("Span validity rate", lambda k: _fmt(m(k, ["span_validity_rate"]))),
        ("Training status", lambda k: (data[k]["status"] or {}).get("status", "N/A" if k == "base" else NA)),
        ("Training time (s)", lambda k: "N/A" if k == "base" else _fmt((data[k]["train"] or {}).get("train_runtime"), 1)),
        ("Trainable parameters", lambda k: _fmt((data[k]["params"] or {}).get("trainable_params"))),
        ("Total parameters", lambda k: _fmt((data[k]["params"] or {}).get("total_params"))),
        ("Peak GPU memory, training (MiB, nvidia-smi upper bound)",
         lambda k: "N/A" if k == "base" else _fmt((data[k]["status"] or {}).get("peak_gpu_memory_mib_nvidia_smi"))),
        ("Saved artifact size (MB)", lambda k: _fmt((data[k]["params"] or {}).get("artifact_size_mb"), 1)),
        ("Inference latency, batch=1 (s/example)", lambda k: _fmt(m(k, ["inference", "mean_latency_batch1_s"]))),
        ("Inference peak GPU memory (MiB)", lambda k: _fmt(m(k, ["inference", "peak_inference_gpu_memory_mib"]), 0)),
    ]
    head = "| Metric | " + " | ".join(n for _, n in SYSTEMS) + " |\n|---|" + "---|" * len(SYSTEMS) + "\n"
    return head + "\n".join(f"| {name} | " + " | ".join(str(fn(k)) for k, _ in SYSTEMS) + " |" for name, fn in rows)


def observations(data: dict[str, dict]) -> list[str]:
    obs: list[str] = []
    f1 = {k: (data[k]["metrics"] or {}).get("exact", {}).get("micro", {}).get("f1") for k, _ in SYSTEMS}
    t1 = {k: (data[k]["metrics"] or {}).get("text", {}).get("micro", {}).get("f1") for k, _ in SYSTEMS}
    for k, name in SYSTEMS[1:]:
        if f1["base"] is not None and f1[k] is not None:
            obs.append(f"{name} exact-span F1 changed by {f1[k] - f1['base']:+.3f} vs base ({f1['base']:.3f} -> {f1[k]:.3f}).")
    if f1["full"] is not None and f1["lora"] is not None:
        obs.append(f"LoRA exact-span F1 is {f1['lora'] - f1['full']:+.3f} relative to full fine-tuning.")
    for k, name in SYSTEMS[1:]:
        if f1[k] is not None and t1[k] is not None and t1[k] - f1[k] > 0.1:
            obs.append(f"{name}: text-match F1 ({t1[k]:.3f}) exceeds exact-span F1 ({f1[k]:.3f}) by "
                       f"{t1[k] - f1[k]:.3f} -> the model finds the entities but gets many character offsets wrong.")
    for k, name in SYSTEMS[1:]:
        tr = data[k]["train"] or {}
        tl, el = tr.get("train_loss_curve"), tr.get("eval_loss_curve")
        if tl and el:
            obs.append(f"{name}: last logged train loss {tl[-1][1]:.4f}, last eval loss {el[-1][1]:.4f} "
                       f"(gap {el[-1][1] - tl[-1][1]:+.4f}; interpret with care - few steps).")
    for k, name in SYSTEMS[1:]:
        st = (data[k]["status"] or {}).get("status")
        if st and st != "COMPLETED":
            obs.append(f"{name} training status is {st}: its numbers must not be compared as a completed run.")
    p = {k: (data[k]["params"] or {}).get("trainable_params") for k, _ in SYSTEMS}
    if p["full"] and p["lora"]:
        obs.append(f"LoRA trained {p['lora']:,} parameters, i.e. {100 * p['lora'] / p['full']:.2f}% of the {p['full']:,} "
                   "updated by full fine-tuning.")
    return obs or [f"{NA}: no results available yet."]


def figures_section(results_dir: Path) -> list[str]:
    """Embed saved figures (if the notebook produced them)."""
    figs = sorted((results_dir / "figures").glob("*.png")) if (results_dir / "figures").exists() else []
    if not figs:
        return ["## Figures", "", f"{NA}: no figures saved yet.", ""]
    return ["## Figures", "", *[f"![{f.stem}](../results/figures/{f.name})" for f in figs], ""]


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--results-dir", type=Path, default=REPO_ROOT / "dpl_01_lora_prep" / "results")
    ap.add_argument("--out", type=Path, default=REPO_ROOT / "dpl_01_lora_prep" / "reports" / "training_results.md")
    args = ap.parse_args()
    data = collect(args.results_dir)
    meta = _load(args.results_dir / "experiment_metadata.json") or {}
    md = ["# DPL 1 - Base vs Full Fine-tuning vs LoRA: results", "",
          "_Auto-generated by `scripts/generate_report.py` from files in `results/`. `NOT_RUN` = no real output exists._", "",
          "## Experiment metadata", "", "```json", json.dumps(meta, indent=2) if meta else NA, "```", "",
          "## Comparison", "", table(data), "",
          "## Observations computed from the numbers above", "", *[f"- {o}" for o in observations(data)], "",
          *figures_section(args.results_dir),
          "## Analysis to be written by the engineer after a real run", "",
          "Answer these using the tables, `per_entity.csv`, `per_dialect.csv` and the loss curves. Do not fill them before running.", "",
          "1. Why is LoRA parameter-efficient, in numbers from this run?",
          "2. What changed in full fine-tuning (all weights, optimizer state) vs LoRA (adapter only)?",
          "3. Did both approaches improve over the base model? On which entities and dialects?",
          "4. Any sign of overfitting (train vs eval loss, exact vs text-match gap)?",
          "5. Do predictions differ between full and LoRA? Inspect `predictions.jsonl` diffs.",
          "6. Which is more practical for the 1-3B PII model in DPL 6, and why?",
          "7. Limitations: 600 train examples, template-based synthetic data, ~120 test examples, single seed.", ""]
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text("\n".join(md), encoding="utf-8")
    print(f"Wrote {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
