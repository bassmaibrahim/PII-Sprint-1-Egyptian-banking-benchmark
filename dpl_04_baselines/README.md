# DPL 4 - Baseline Experiments

> **Status: NOT STARTED.** This README documents the plan; nothing described under "Implementation steps" exists yet.

## Objective
Implement and evaluate four baselines - Regex + Checksums, Presidio + Bayanat, GLiNER Multi, Large LLM zero-shot - reporting Precision, Recall, F1 and latency per entity and dialect on the DPL 3 eval set.

## Scope
Four systems, one shared evaluation harness (`shared/metrics/span_metrics.py`). **Open questions:** What exactly is 'Bayanat' (an NER model? a dataset? a Presidio recognizer pack?) and how is it accessed? Which GLiNER multilingual checkpoint? Which large LLM / provider / budget, and are API calls with synthetic-only text acceptable? Hardware for latency numbers (CPU vs GPU, batch size)? Span matching policy (exact vs partial)?

## Technical background
Rule-based systems excel at structured identifiers (checksums remove false positives) and fail on names/addresses; NER-style models generalise to names but are weak on long digit strings; LLMs are flexible but slow, costly and poor at character offsets. Latency must be measured on stated hardware with warm-up and reported as median/p95.

## Required inputs
Frozen eval set (DPL 3); taxonomy validation rules (DPL 2); credentials/endpoints for external services (**not provided; never commit**).

## Expected outputs
One adapter per baseline emitting the common prediction format; `evaluation/` harness; per-entity, per-dialect, latency tables in `reports/`.

## Implementation steps
1. Define prediction interface (JSONL with spans). 2. Implement regex+checksum (Luhn, IBAN mod-97, national-ID structure). 3. Presidio custom recognizers + Bayanat integration (once defined). 4. GLiNER inference with label prompts. 5. LLM zero-shot with a fixed prompt + JSON parser. 6. Run all on frozen eval set; measure latency. 7. Error analysis.

## Dependencies (software)
presidio-analyzer, GLiNER, an LLM client (TBD) - versions to be pinned when implemented.

## Acceptance criteria
All four baselines run end to end on the eval set; metrics per entity and dialect reproducible from a single command; latency protocol documented; error analysis written.

## Testing and validation
Unit tests for each checksum/regex on known-good/bad values; harness test on toy predictions; determinism check where applicable.

## Dependencies on other DPLs
**Needs:** DPL 2, 3. **Needed by:** DPL 7. Shares metric code with DPL 1/6/7.

## Deliverables
Baseline code, results tables, latency report, error analysis.

## Current implementation status
**NOT STARTED** - structure and documentation only. No implementation exists for this DPL yet.
