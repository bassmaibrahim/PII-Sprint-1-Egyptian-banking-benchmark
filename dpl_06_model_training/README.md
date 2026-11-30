# DPL 6 - Model Training (two candidates)

> **Status: NOT STARTED.** This README documents the plan; nothing described under "Implementation steps" exists yet.

## Objective
Train (a) an Arabic-encoder token classifier and (b) a 1-3B LLM fine-tuned with LoRA that emits JSON spans, then evaluate both on the DPL 3 eval set.

## Scope
Two candidates. **Open questions:** Which Arabic encoder (e.g. an AraBERT/CAMeLBERT-family model - choice and licence to be decided with evidence)? Which 1-3B LLM and licence? Compute budget? Token-classification scheme (BIO vs BILOU)? How are Franco-Arabic and mixed-script inputs handled by the encoder tokenizer?

## Technical background
Token classifiers give exact character offsets via subword alignment and are fast; LLMs give flexibility and structured JSON but are weaker at offsets (DPL 1 will quantify this on a toy scale) and slower. Use DPL 1 learnings for LoRA config. Evaluate with the same harness as baselines.

## Required inputs
DPL 5 splits; DPL 3 eval set; compute; DPL 1 findings.

## Expected outputs
Trained encoder and LoRA adapter (stored outside git), configs, training logs, evaluation reports.

## Implementation steps
1. Select models with justification. 2. Build tokenization/label alignment for the encoder. 3. Train encoder; tune lightly on validation. 4. Train LoRA LLM on JSON-span targets (LLaMA-Factory). 5. Evaluate both with the shared harness incl. latency. 6. Save configs/seeds.

## Dependencies (software)
transformers, peft, LLaMA-Factory, torch (pins TBD after DPL 1 run).

## Acceptance criteria
Both candidates trained reproducibly from configs; evaluated per entity/dialect on the frozen eval set; checkpoints not committed; model cards written.

## Testing and validation
Tokenization-alignment tests (round-trip char spans), JSON-output parser tests, seeded smoke training run.

## Dependencies on other DPLs
**Needs:** DPL 5 (data), DPL 3 (eval), DPL 1 (LoRA know-how). **Needed by:** DPL 7.

## Deliverables
Two trained candidates, configs, logs, evaluation reports, model cards.

## Current implementation status
**NOT STARTED** - structure and documentation only. No implementation exists for this DPL yet.
