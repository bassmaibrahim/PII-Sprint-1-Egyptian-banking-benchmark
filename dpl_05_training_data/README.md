# DPL 5 - Training Data Preparation

> **Status: NOT STARTED.** This README documents the plan; nothing described under "Implementation steps" exists yet.

## Objective
Produce training-ready data: a synthetic Egyptian banking PII generator (extending the DPL 1 toy generator) and cleaned Bayanat/SITR training splits, with validation, deduplication and credential/secret stripping.

## Scope
Synthetic generator; Bayanat/SITR cleaning; train/val/test prep. **Open questions:** What are Bayanat and SITR (format, size, licence, access)? Do they contain real PII or secrets? What counts as a 'credential/secret' to strip (passwords, API keys, OTP, PIN, CVV, tokens)? How is the label schema mapped from the source data to our taxonomy? Is the license compatible with model training and redistribution?

## Technical background
Template-level split separation (as in DPL 1) prevents leakage; near-duplicate detection (MinHash or masked-skeleton hashing) catches paraphrased leakage. Secret stripping should be deterministic, logged (counts only, never the secret) and verified by scanners (regex + entropy). Generated identifiers should be non-issuable (see `docs/data_security.md`).

## Required inputs
Frozen taxonomy; Bayanat/SITR access (**not yet provided**); DPL 3 eval set (for leakage checks only - never for training).

## Expected outputs
Versioned train/val/test splits, generator code + config, cleaning pipeline, validation + leakage reports, data card.

## Implementation steps
1. Resolve data access/licence. 2. Map source labels to taxonomy. 3. Build cleaning pipeline (normalise, dedupe, strip secrets). 4. Extend generator with more templates/dialect variation. 5. Leakage check vs DPL 3. 6. Freeze splits, hash, document.

## Dependencies (software)
Python, DPL 1 generator, dedup library (TBD).

## Acceptance criteria
No secrets/credentials remain (scanner clean); zero overlap with DPL 3 eval set (exact + near-duplicate); invalid-span rate 0; split statistics reported; reproducible from config + seed.

## Testing and validation
Span validation, secret-scanner tests with planted fake secrets, dedup tests, determinism test, leakage test vs eval set.

## Dependencies on other DPLs
**Needs:** DPL 2, DPL 3 (for leakage check), DPL 1 (generator base). **Needed by:** DPL 6.

## Deliverables
Training splits, generator, cleaning code, validation reports, data card.

## Current implementation status
**NOT STARTED** - structure and documentation only. No implementation exists for this DPL yet.
