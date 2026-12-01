# DPL 1 - Base vs Full Fine-tuning vs LoRA: results summary

**Source of the numbers:** copied from the report that the Colab notebook generated (Section 8) in one real run (single seed 42, ~120 test sentences).
They are **not** yet backed by committed files: copy `results/` into the repo and re-check every value against `results/*/metrics.json`, `run_status.json` and `param_counts.json`.
The auto-generated version of this report is `reports/training_results.md` (written by `scripts/generate_report.py`); this file is the hand-checked summary for the mentor.

## Setup
- Model: `Qwen/Qwen2.5-0.5B-Instruct` (494.0 M parameters, measured). Task: extract PII entities as JSON `{"entities": [{"text","start","end","label"}]}`.
- Data: 600 / 100 / 120 synthetic train / validation / test sentences, 4 dialects, 10 labels, template-disjoint splits (leakage check: 0 shared templates, texts, skeletons).
- Stack: LLaMA-Factory 0.9.6.dev0 (commit `1dd33bae0f560f05549a9fd9a9492348ee2589a6`), transformers 5.17.0, peft 0.18.1, trl 0.24.0, accelerate 1.11.0, torch 2.14.1+cu130. GPU: ~14.6 GB VRAM (confirm the model name from `nvidia-smi`).
- Training (identical except where noted): fp16, 3 epochs (~114 steps), effective batch 16, cosine schedule, warmup 10%, weight decay 0.01, `cutoff_len` 1024.
  Full FT: learning rate 1e-5, all parameters. LoRA: learning rate 1e-4, r=16, alpha=32, dropout 0.05, all linear layers.
- Both training runs finished with status `COMPLETED`.

## Results

| Metric | Base Model | Full Fine-tuning | LoRA |
|---|---|---|---|
| Precision (exact span) | 0.000 | 0.010 | 0.005 |
| Recall (exact span) | 0.000 | 0.010 | 0.005 |
| F1 (exact span) | 0.000 | 0.010 | 0.005 |
| F1 (text match, offsets ignored) | 0.065 | **0.873** | 0.788 |
| Whole-example exact match | 0.000 | 0.217 | 0.217 |
| Invalid JSON rate (strict / lenient) | 1.000 / 0.008 | 0.000 / 0.000 | 0.000 / 0.000 |
| Span validity rate | 0.006 | 0.010 | 0.010 |
| Training time (s, `train_runtime`) | N/A | 322.9 | 342.2 |
| Trainable parameters | 494,032,768 | 494,032,768 | 8,798,208 (1.78%) |
| Total parameters | 494,032,768 | 494,032,768 | 502,830,976 |
| Peak GPU memory, training (MiB, nvidia-smi, upper bound) | N/A | 12,605 | 5,915 |
| Saved weights size | **to re-measure** | **to re-measure** | **to re-measure** |
| Inference latency, batch 1 (s/example) | 6.136 | 2.473 | 5.390 |
| Inference peak GPU memory (MiB) | 1,065 | 1,043 | 1,135 |
| Last train loss / last eval loss | N/A | 0.0476 / 0.3237 | 0.0772 / 0.2863 |

*Saved weights size:* the first run printed 7,560.5 MB (full) and 156.5 MB (LoRA), but that figure also counted checkpoint/optimizer files. The script now counts weights only; re-run `param_counts.py` and fill this row in.
*Whole-example exact match* is almost entirely sentences with no entities predicted correctly (0.217 is about 26 of 120 sentences, my inference), so it is not a useful quality signal while offsets are wrong.
*Not yet checked:* per-entity and per-dialect results (`per_entity.csv`, `per_dialect.csv`), and the maximum token length of the training examples (the original check was buggy; fixed in the notebook).

## Key findings
1. **Fine-tuning works for finding entities.** Text-match F1 rises from 0.065 (base) to 0.873 (full) and 0.788 (LoRA); invalid JSON drops to 0.
2. **Character offsets are almost always wrong** (exact-span F1 about 0.01) even when the entity text and label are right. Design consequence for DPL 6: have the LLM return only text and label and compute offsets in code, or use the encoder token classifier.
3. **Base model is unusable zero-shot:** it wraps JSON in markdown fences, extracts words such as "العميل" as PERSON and invents labels (e.g. `LOCATION`).
4. **LoRA vs full:** full is about 8.5 text-match points better. LoRA trains 1.78% of the parameters and used about 2.1x less peak GPU memory, but was not faster to train. The learning rates differ (1e-5 vs 1e-4) and this is one run, so the gap cannot be attributed to the method alone.
5. **Overfitting signal:** train loss falls to 0.05-0.08 while eval loss rises from about 0.21 (first evaluation, step 20) to 0.32 (full) and 0.29 (LoRA).
6. **Label confusion seen in samples:** CIF predicted as NATIONAL_ID in some examples despite the cue "رقم العميل" (check `per_entity.csv`).
7. LoRA's higher latency is probably the unmerged adapter (not tested); merge before measuring deployment latency.

## Limitations
600 training examples from fixed templates; ~120 test sentences (some entities under 20 occurrences, e.g. ACCOUNT has 7); one seed, one run; different learning rates for the two methods; synthetic data much easier than real banking text; results on a 0.5B model may not transfer to the 1-3B model of DPL 6.
.csv and per_dialect.csv and compare the text rows. From the samples, PERSON, ADDRESS and AMOUNT strings were right, and CIF was sometimes labelled NATIONAL_ID.
r new ones. That second explanation is my hypothesis, and I haven't tested it. To test it, train without offsets, or measure loss only on text and label tokens. Be careful with the conclusion: loss rising does not mean the task got worse, because text-match F1 stayed high at 0.87 and 0.79.
