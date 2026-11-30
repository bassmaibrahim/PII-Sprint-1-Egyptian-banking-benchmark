# DPL 3 - Egyptian Banking Evaluation Dataset

> **Status: NOT STARTED.** This README documents the plan; nothing described under "Implementation steps" exists yet.

## Objective
Build ~1,500 annotated sentences covering Egyptian Arabic, MSA, English and Franco-Arabic with double annotation, disagreement resolution and inter-annotator agreement (IAA). This is the frozen 'ruler' used by DPL 4 and DPL 7.

## Scope
~1,500 sentences; four dialects; all taxonomy entities; negatives and look-alike identifiers. **Open questions:** where do the sentences come from (synthetic, rewritten real messages, public corpora)? Is real customer text allowed at all? Which annotation tool (Label Studio, Doccano, spreadsheet)? Who are the annotators? Target per-dialect and per-entity counts? Which IAA statistic (span-level F1 between annotators and/or Cohen's kappa at token level)?

## Technical background
An eval set must be disjoint from all training data (DPL 5) and frozen before baselines are run. Double annotation + adjudication gives a quality estimate. For span tasks, plain accuracy is misleading; report pairwise span-F1 and token-level kappa. Keep a stratification table (dialect x entity x kind) so rare entities are not <20 examples.

## Required inputs
Frozen taxonomy (DPL 2); sentence source (**undecided**); annotator availability (**unknown**); data-security rules (`docs/data_security.md`).

## Expected outputs
`data/eval_v1.jsonl` (schema in `schemas/`), `reports/iaa_report.md`, adjudication log, dataset card (sources, licence, limitations).

## Implementation steps
1. Decide sourcing and legal/privacy constraints. 2. Define JSONL schema (extend DPL 1 schema; keep the offset convention). 3. Build stratified candidate pool. 4. Pilot-annotate 50 sentences, fix guidelines. 5. Double-annotate all. 6. Compute IAA, adjudicate, freeze, hash and tag. 7. Write dataset card.

## Dependencies (software)
Annotation tool (TBD), Python, `shared/data_utils/spans.py`, `shared/metrics/span_metrics.py` (reusable for IAA).

## Acceptance criteria
~1,500 sentences; all four dialects represented; each entity has enough examples for per-entity metrics (threshold to be agreed); IAA reported per entity and dialect; zero invalid spans; leakage check against DPL 5 passes; frozen version tagged.

## Testing and validation
Span validity, schema validation, duplicate/near-duplicate scan, leakage check vs training data, IAA recomputation test on a toy example.

## Dependencies on other DPLs
**Needs:** DPL 2. **Needed by:** DPL 4, 6 (test only), 7. **Must stay disjoint from:** DPL 5 training data.

## Deliverables
Frozen eval set, schema, IAA report, adjudication log, dataset card.

## Current implementation status
**NOT STARTED** - structure and documentation only. No implementation exists for this DPL yet.
