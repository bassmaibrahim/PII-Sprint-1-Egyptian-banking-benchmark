# DPL 1 - LoRA & LLaMA-Factory Prep (Full Fine-tuning vs LoRA)

## Objective
Understand LoRA, PEFT, quantization and LLaMA-Factory by running a **fair, reproducible toy experiment**: Base model vs Full fine-tuning vs LoRA on Egyptian banking PII extraction (JSON spans), and document methodology, results and limitations.

## Scope
Toy scale: `Qwen/Qwen2.5-0.5B-Instruct`, 600/100/120 synthetic train/validation/test messages, 10 entity labels, 4 dialects, ~3 epochs. It teaches the *method*; it does not select the final model (DPL 6).

## Technical background
`research/lora_finetuning_guide.md` (20-topic guide), `lora_glossary.md`, `llamafactory_guide.md`, `hardware_requirements.md`.

## Required inputs
Nothing external: data is generated. For the GPU run: a Colab T4 (or better), internet (Hugging Face + GitHub).

## Expected outputs
`data/{train,validation,test}.jsonl`, `data/dataset_statistics.json`, `data/llamafactory/*`, `results/{base,full,lora}/*`, `results/experiment_metadata.json`, `reports/training_results.md`.

## Layout
```
data/                generate_dataset.py, schemas/pii_example.schema.json, *.jsonl, dataset_statistics.json, llamafactory/
configs/             full_finetuning.yaml, lora_finetuning.yaml, alternatives/
scripts/             validate_dataset, convert_to_llamafactory, run_training, run_inference, evaluate,
                     param_counts, collect_training_info, estimate_memory, generate_report
notebooks/           dpl01_full_vs_lora_colab.ipynb
research/            guide, glossary, LLaMA-Factory guide, hardware requirements
reports/             training_results_template.md (+ generated training_results.md after a run)
results/             written by real runs only
```
*Structural deviation:* `dataset_info.json` lives in `data/llamafactory/` (not `configs/`) because LLaMA-Factory resolves dataset files relative to `dataset_dir`; keeping it beside the files avoids brittle relative paths.

## Implementation steps (reproduce everything)
```bash
# 0. local checks (no GPU)
pip install -r requirements.txt
python dpl_01_lora_prep/data/generate_dataset.py --seed 42
python dpl_01_lora_prep/scripts/validate_dataset.py
python dpl_01_lora_prep/scripts/convert_to_llamafactory.py
python -m unittest discover -s tests -t .
# 1. GPU experiment: open the Colab notebook (docs/colab_guide.md) and run it top to bottom
# 2. CLI equivalent on a GPU machine with LLaMA-Factory installed:
python dpl_01_lora_prep/scripts/run_training.py --name full --config dpl_01_lora_prep/configs/full_finetuning.yaml
python dpl_01_lora_prep/scripts/run_training.py --name lora --config dpl_01_lora_prep/configs/lora_finetuning.yaml
python dpl_01_lora_prep/scripts/run_inference.py --model Qwen/Qwen2.5-0.5B-Instruct --out dpl_01_lora_prep/results/base/predictions.jsonl
python dpl_01_lora_prep/scripts/run_inference.py --model outputs/dpl01/full --out dpl_01_lora_prep/results/full/predictions.jsonl
python dpl_01_lora_prep/scripts/run_inference.py --model Qwen/Qwen2.5-0.5B-Instruct --adapter outputs/dpl01/lora --out dpl_01_lora_prep/results/lora/predictions.jsonl
for s in base full lora; do python dpl_01_lora_prep/scripts/evaluate.py --predictions dpl_01_lora_prep/results/$s/predictions.jsonl --out-dir dpl_01_lora_prep/results/$s; done
python dpl_01_lora_prep/scripts/generate_report.py
```

## Data
* Schema: `data/schemas/pii_example.schema.json`. Offsets: **0-based, end-exclusive, Unicode code points** of the exact `text`; verified by `shared.data_utils.spans` for every example (never hand-written).
* Generator: deterministic (`--seed`), configurable sizes (`--n-train/--n-val/--n-test`) and dialect mix (`--dialect-weights`). 20 templates per dialect incl. no-PII and look-alike-number negatives; 30% of Arabic examples use Arabic-Indic digits; several number formats per entity.
* **Leakage control:** templates are split-disjoint (stratified by dialect and kind, re-shuffled until every split covers all labels); also checked: no shared exact text or masked skeleton across splits.
* **Synthetic-safety choices:** see `docs/data_security.md` (IDs with unassigned governorate `00`, IBAN check digits `00`, card BIN `0000`, `example.*` emails).
* **Known limitations:** template-based => easy; test has ~120 examples (some entities <20 occurrences); noun/phrase variety limited.
* Training format: alpaca `{instruction,input,output}`; `output` = `{"entities":[{"text","start","end","label"}...]}` sorted by start; round-trip validated by the converter.

## Experiment design - what is equal and what differs
| | Full FT | LoRA |
|---|---|---|
| Base checkpoint, data, split, prompt/template, `cutoff_len`, epochs, effective batch (16), scheduler, warmup, weight decay, seed, precision (fp16) | **same** | **same** |
| Trainable parameters | all (~494 M) | adapters only (~8.8 M, to be measured) |
| Learning rate | 1e-5 | 1e-4 |
| Notes | AdamW states for all weights | r=16, alpha=32, dropout 0.05, all linear layers |
Evaluation is identical for all three systems: same inference script, greedy decoding, same parser/metrics. Different learning rates are intentional (each near its usual regime) and a documented trade-off, not an oversight.

## Acceptance criteria
- [x] Data generates deterministically; all spans valid; no template/text/skeleton leakage (unit-tested)
- [x] Conversion to LLaMA-Factory format validated; configs parse
- [x] Metrics code unit-tested (exact vs text match, invalid JSON, fenced JSON)
- [ ] Notebook executed on a GPU, status of each run recorded honestly
- [ ] Report generated from real outputs and analysis questions answered by the engineer

## Testing and validation
`python -m unittest discover -s tests -t .` -> 42 tests (whole repo) (spans, Luhn, generator determinism, split disjointness, label coverage, dialect weights, safety markers, converter round-trip, metrics). Not covered: anything needing a GPU or network (training, inference, LLaMA-Factory installation, notebook cells' runtime behaviour).

## Dependencies on other DPLs
Provides: span/metrics utilities, offset convention, generator seed for DPL 5, LoRA know-how for DPL 6. Needs nothing. Its entity-policy choices (decoys) are **toy decisions** to be superseded by DPL 2.

## Deliverables
Guide + glossary + LLaMA-Factory guide + hardware doc; data + generator + schema; configs; Colab notebook; scripts; report template + generator; troubleshooting, Colab and GitHub guides.

## Current implementation status
**IMPLEMENTED_NOT_RUN.** Everything above exists and the non-GPU parts are tested locally. The Colab notebook, LLaMA-Factory installation, both training runs, inference and evaluation on real models have **not been executed**. No results exist; `results/` is empty by design.
