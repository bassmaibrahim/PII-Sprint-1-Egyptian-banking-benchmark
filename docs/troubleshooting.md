# Troubleshooting

| Symptom | Likely cause | Fix |
|---|---|---|
| `llamafactory-cli: command not found` after install | install not finished / runtime not restarted | restart Colab runtime, re-run setup cells; `pip install -e /content/LLaMA-Factory[torch,metrics]` |
| pip dependency-conflict warnings in Colab | Colab preinstalls torch/numpy | usually harmless; if import errors appear, restart runtime once |
| `ValueError/KeyError ... unexpected argument` in YAML | config key not supported by installed version | check LLaMA-Factory examples at your commit; e.g. `eval_strategy` vs `evaluation_strategy` |
| `Dataset ... not found in dataset_info.json` | wrong `dataset_dir` or conversion not run | run `convert_to_llamafactory.py`; run commands from repo root |
| `CUDA out of memory` (status FAILED_RESOURCE_LIMIT) | full FT optimizer states + activations > VRAM | restart runtime; lower `per_device_train_batch_size` (raise accumulation to keep effective 16); confirm checkpointing in log; `alternatives/full_finetuning_lowmem.yaml` (declare it); bigger GPU |
| OOM only at eval | eval batch too large | `per_device_eval_batch_size=1` |
| `CUDA error: no kernel image` / driver mismatch | torch/CUDA mismatch after pip changes | restart; do not manually reinstall torch in Colab |
| Loss is `nan` from step 1 (fp16) | fp16 overflow | try bf16 on A100/L4; lower LR; report as failed - do not silently change precision for one run only |
| Loss does not decrease | LR too low/high; labels masked wrongly; truncation | check max token length < `cutoff_len`; check template; try LoRA LR 5e-5..2e-4 |
| Model outputs prose instead of JSON after tuning | prompt mismatch between training and inference | `run_inference.py --print-prompt`; compare with LLaMA-Factory template |
| Invalid JSON = 100% for base | model wraps JSON in markdown fences | expected; compare strict vs lenient rate |
| Inference OOM with batch 8 | long generations | `--batch-size 2`, `--max-new-tokens 384` |
| HF download errors / rate limits | network | `HF_TOKEN` in `.env`/Colab secrets; retry |
| `ModuleNotFoundError: shared` | running from wrong directory | run from repo root, or `pip install -e .` |
| Notebook `git clone` fails | placeholder `REPO_URL`, private repo | set real URL; for private repos use a PAT stored in Colab Secrets (never in the notebook) |
