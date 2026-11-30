# DPL 7 - Comparison & Architecture Selection

> **Status: NOT STARTED.** This README documents the plan; nothing described under "Implementation steps" exists yet.

## Objective
Compare trained candidates with baselines per entity and dialect, evaluate latency and resource needs, recommend the best architecture (possibly hybrid) and write the final technical report.

## Scope
All systems from DPL 4 and 6. **Open questions:** Decision criteria and weights (accuracy vs latency vs cost vs on-prem constraints)? Minimum acceptable recall per entity (PII leakage risk is asymmetric)? Deployment target and hardware?

## Technical background
A hybrid is plausible: checksum-validated rules for structured IDs plus a model for names/addresses, with a router or span-merge policy. Compare with confidence intervals (bootstrap) because eval sets are small; consider cost per 1k messages.

## Required inputs
Results from DPL 4 and DPL 6; resource measurements; decision criteria (**to be agreed**).

## Expected outputs
Comparison tables/plots, error analysis, architecture decision record, final report.

## Implementation steps
1. Collect all predictions in the common format. 2. Recompute metrics with one script. 3. Bootstrap confidence intervals. 4. Analyse per entity/dialect/latency/cost. 5. Prototype hybrid merge policy. 6. Write ADR and report.

## Dependencies (software)
pandas, matplotlib, `shared/metrics`.

## Acceptance criteria
Single command reproduces every number in the report; recommendation justified against agreed criteria; limitations stated; ADR merged.

## Testing and validation
Metric-recompute test against stored predictions; merge-policy unit tests (overlap resolution).

## Dependencies on other DPLs
**Needs:** DPL 4, 6 (transitively 2, 3, 5).

## Deliverables
Final report, architecture ADR, plots, reproducible analysis scripts.

## Current implementation status
**NOT STARTED** - structure and documentation only. No implementation exists for this DPL yet.
