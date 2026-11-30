# Experiment tracking

DPL 1 uses plain files (no external service): each run writes to `dpl_01_lora_prep/results/<run>/` (`run_status.json`, `config_used.yaml`, `training_summary.json`, `param_counts.json`, `metrics.json`, per-entity/dialect CSVs, `predictions.jsonl`) and a top-level `experiment_metadata.json` (commits, library versions, GPU, overrides, seed).
Heavy artefacts (`outputs/`) are never committed. For DPL 6+ a tracker (e.g. Weights & Biases or MLflow) can be added - **decision pending**; use `WANDB_API_KEY` from `.env` if chosen.
Rules: every reported number must trace to a file produced by code; record seed, data hash, config, commit; one change per experiment when comparing.
