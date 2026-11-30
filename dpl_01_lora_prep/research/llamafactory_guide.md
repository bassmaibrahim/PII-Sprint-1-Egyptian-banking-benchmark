# LLaMA-Factory guide (as used in DPL 1)

**Evidence:** CLI forms below were confirmed from LLaMA-Factory's bundled `examples/README.md` (seen via mirrors of the official repo). YAML key names come from the same example family and from knowledge of recent versions - **verify against the commit you install** (the notebook prints it). LLaMA-Factory rejects unknown config keys, so a wrong key fails immediately rather than silently.

## Commands
```bash
llamafactory-cli train  path/to/config.yaml                 # train (verified form)
llamafactory-cli train  config.yaml learning_rate=5e-5      # key=value overrides on the CLI (documented in examples README)
llamafactory-cli export merge_config.yaml                   # merge LoRA into base (verified form)
llamafactory-cli chat   inference_config.yaml               # interactive test (verified form)
FORCE_TORCHRUN=1 llamafactory-cli train config.yaml         # force torchrun / multi-GPU
```

## Config anatomy (see `configs/*.yaml`)
| Section | Keys we use | Notes |
|---|---|---|
| model | `model_name_or_path`, `trust_remote_code` | HF hub id or local dir (full FT output dir is a valid model path) |
| method | `stage: sft`, `do_train`, `finetuning_type: full|lora`, `lora_rank/alpha/dropout/target` | `lora_target: all` = all linear layers |
| dataset | `dataset`, `eval_dataset`, `dataset_dir`, `template`, `cutoff_len` | `template: qwen` must match the model family; `dataset_dir` contains `dataset_info.json` |
| output | `output_dir`, `logging_steps`, `save_steps`, `plot_loss`, `overwrite_output_dir`, `report_to` | `save_steps` > total steps => only the final model is saved |
| train | batch size, accumulation, `learning_rate`, `num_train_epochs`, `lr_scheduler_type`, `warmup_ratio`, `weight_decay`, `fp16`, `seed` | `fp16` for T4, `bf16` for A100/L4 |
| eval | `per_device_eval_batch_size`, `eval_strategy`, `eval_steps` | older versions called it `evaluation_strategy` |

## Dataset registration
`data/llamafactory/dataset_info.json` maps names to files and columns:
```json
{"egy_pii_train": {"file_name": "train_alpaca.json", "columns": {"prompt": "instruction", "query": "input", "response": "output"}}}
```
`file_name` is resolved relative to `dataset_dir`.

## What LLaMA-Factory does *not* do for us here (and what we do instead)
* Our evaluation (JSON parsing, span validation, per-entity/dialect metrics) is custom: `scripts/run_inference.py` + `shared/metrics`. Using one HF-based inference path for base/full/LoRA keeps the comparison fair.
* Peak GPU memory and run status are captured by `scripts/run_training.py` (nvidia-smi sampling), since the training runs in a subprocess.

## Known caveats
* Dependency drift: LLaMA-Factory pins its own `transformers`/`peft`/`trl` ranges and moves fast; **pin the commit** (`LLAMAFACTORY_REF`) after your first success.
* Gradient checkpointing is, to our knowledge, enabled by default; confirm in the training log (not asserted here).
* Prompt parity between LLaMA-Factory's `qwen` template and `apply_chat_template` should be checked once (`--print-prompt`).
