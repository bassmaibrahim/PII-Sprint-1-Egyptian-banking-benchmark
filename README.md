# Egyptian Banking PII Benchmark + Small Model (Pianat.ai - PII Sprint 1)

Goal: build a reproducible benchmark and a small, fast model that detects **Egyptian banking PII** in
Egyptian Arabic, MSA, English and Franco-Arabic text, and recommend the best architecture (possibly hybrid).

> **Status (read this first):** DPL 2 has a full *draft* (12 decisions pending). DPL 1 is *implemented but not yet executed on a GPU* (code, data and tests run locally; the Colab
> experiment has not been run, so there are **no results yet**). DPL 3-7 are documented placeholders. Hand-off notes: [`docs/senior_handoff_dpl1_dpl2.md`](docs/senior_handoff_dpl1_dpl2.md). See [`SPRINT_TRACKER.md`](SPRINT_TRACKER.md).

## The sprint at a glance

| DPL | Work package | Depends on | Status |
|---|---|---|---|
| [1](dpl_01_lora_prep/README.md) | LoRA + LLaMA-Factory prep: Full FT vs LoRA toy experiment | - | Implemented, **experiment not yet run** |
| [2](dpl_02_pii_taxonomy/README.md) | Egyptian banking PII taxonomy | - | **Draft v0.1, awaiting review** |
| [3](dpl_03_eval_dataset/README.md) | ~1,500-sentence evaluation set, double annotated | 2 | Not started |
| [4](dpl_04_baselines/README.md) | Baselines: Regex+checksums, Presidio+Bayanat, GLiNER, LLM zero-shot | 2, 3 | Not started |
| [5](dpl_05_training_data/README.md) | Synthetic generator + cleaned Bayanat/SITR splits | 2, 3 (leakage), 1 | Not started |
| [6](dpl_06_model_training/README.md) | Arabic encoder token classifier + 1-3B LoRA LLM | 5, 3, 1 | Not started |
| [7](dpl_07_comparison/README.md) | Comparison, architecture choice, final report | 4, 6 | Not started |

```
2 taxonomy -> 3 eval set -> 4 baselines -----------\
     \-------> 5 training data -> 6 candidates ----> 7 comparison
1 LoRA prep ---------------------^ (know-how)
```

## Repository layout

```
configs/            project-wide config (entity registry, seeds)
docs/               architecture, scope, data security, conventions, experiment tracking, decisions (ADRs)
shared/             code reused by every DPL: labels, span validation, checksums, metrics, logging
tests/              unit tests (run locally, no GPU)
dpl_01_lora_prep/   fully implemented toy experiment (see its README)
dpl_02 ... dpl_07   documented placeholders with acceptance criteria
```

## Quick start (local, no GPU)

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python dpl_01_lora_prep/data/generate_dataset.py --seed 42     # regenerates the synthetic data (byte-identical)
python dpl_01_lora_prep/scripts/validate_dataset.py           # schema + spans + leakage
python dpl_01_lora_prep/scripts/convert_to_llamafactory.py    # alpaca files for LLaMA-Factory
python -m pytest -q          # or: python -m unittest discover -s tests -t .
```

GPU experiment: open `dpl_01_lora_prep/notebooks/dpl01_full_vs_lora_colab.ipynb` in Google Colab ([guide](docs/colab_guide.md), [GitHub setup](docs/github_setup.md)).

## Project-wide conventions (details in `docs/`)

* **Offsets:** zero-based, `end` exclusive, in Unicode code points of the exact original string. Validated programmatically, never hand-written.
* **Reproducibility:** fixed seeds, config-driven runs, recorded library versions, deterministic generators.
* **Data safety:** only synthetic data in git. No credentials, real PII, private datasets or checkpoints. See [`docs/data_security.md`](docs/data_security.md).
* **Honest reporting:** results files are generated from real runs; missing runs print `NOT_RUN`.
* **Docs stay in sync:** when a DPL changes shared schemas or interfaces, update this README, `docs/` and the affected DPL READMEs in the same PR.

## Open decisions requiring confirmation

See [`docs/decisions/README.md`](docs/decisions/README.md) and the per-DPL "Open questions".
