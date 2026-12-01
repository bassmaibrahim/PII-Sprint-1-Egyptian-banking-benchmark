# Senior hand-off: DPL 1 and DPL 2

## Q: does the repo already use a model smaller than 0.6B for LoRA?
**Yes.** `dpl_01_lora_prep/configs/lora_finetuning.yaml` uses `Qwen/Qwen2.5-0.5B-Instruct` (0.49B parameters per its model card). No new LoRA code is needed.
For a **LoRA-only** run set `RUN_FULL_FT = False` in the notebook settings cell.

## DPL 1 - what to show the senior (after the Colab run)
| Show | File | Why |
|---|---|---|
| Executed notebook with outputs | `notebooks/dpl01_full_vs_lora_colab.ipynb` (Colab: *File -> Download -> .ipynb*, keeps outputs) | proof the experiment ran |
| Metrics (JSON/CSV) | `results/{base,full,lora}/metrics.json`, `per_entity.csv`, `per_dialect.csv` | the numbers |
| Run status + config used | `results/*/run_status.json`, `config_used.yaml`, `experiment_metadata.json` | honesty + reproducibility (versions, commits, GPU) |
| Predictions | `results/*/predictions.jsonl` | real before/after examples |
| Figures | `results/figures/*.png` | F1 per entity/dialect, loss curves |
| Generated report **+ your own analysis** | `reports/training_results.md` (answer the 7 questions at its end) | methodology, results, limitations |
| Knowledge docs | `research/lora_finetuning_guide.md`, `lora_glossary.md`, `llamafactory_guide.md`, `hardware_requirements.md` | "review LoRA, PEFT, quantization, LLaMA-Factory" |

## DPL 1 - what YOU must do / update
1. Run the notebook on a GPU (Colab T4); if full FT prints FAILED_RESOURCE_LIMIT, report it as such (do not hide it).
2. Fill `REPO_URL`; after a successful run pin `LLAMAFACTORY_REF` to the printed commit and write the printed library versions into `requirements.txt` notes.
3. Write the analysis section of `reports/training_results.md` in your own words.
4. Update: `SPRINT_TRACKER.md` (status), `dpl_01_lora_prep/README.md` ("Current implementation status": executed? date, GPU), `docs/decisions/` (accept/reject ADR 0001 and 0003).
5. Commit only small result files (not `outputs/`).

## DPL 2 - what to show the senior
`taxonomy/entities.md` (+ `.yaml`), `taxonomy/open_questions.md` (**bring this to the meeting**), `examples/examples_catalog.md`, `annotation_guidelines/guidelines.md`, and the checker output (`scripts/validate_taxonomy_examples.py`).
DPL 2 - what YOU must do: review all [PROPOSAL]s critically, get answers to OQ-01..OQ-12, ask for authoritative sources and real de-identified samples, update the files, write one ADR per decision, bump to v1.0 and tag `taxonomy-v1.0`.

## Files related to DPL 1 and DPL 2
| File | DPL 1 | DPL 2 |
|---|---|---|
| `shared/schemas/labels.py`, `configs/entities.yaml` | uses labels | owns definitions |
| `shared/data_utils/spans.py` | validates generated spans | validates example spans |
| `shared/data_utils/validators.py` | (not used) | Luhn/IBAN/ID/phone rules |
| `dpl_01_lora_prep/data/generate_dataset.py` | generates toy data (decoy decision = toy) | must be aligned with the final taxonomy afterwards |
| `docs/data_security.md`, `docs/data_conventions.md` | both | both |
| `docs/decisions/` | ADR 0001, 0003 | one ADR per OQ |

## After DPL 2 is frozen: sync DPL 1
The toy generator and instruction text encode provisional choices (decoys not labelled, `AMOUNT` always with currency, IDs with governorate 00). Re-check them against the final taxonomy and regenerate if they differ.

## Extra (not required): Claude API demo
`dpl_04_baselines/llm_zero_shot/claude_demo/` - see its README. Offline-tested only; ask the senior before using any external API in the sprint.
