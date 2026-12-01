# DPL 2 - Egyptian Banking PII Taxonomy

> **Status: DRAFT v0.1 (drafted, awaiting senior review).** A first draft of every deliverable exists (see `DELIVERABLES.md`); nothing is frozen or reviewed.

## Objective
Define the PII entity set for Egyptian banking text with precise definitions, examples, edge cases, validation rules and annotation guidelines. This is the contract every later DPL depends on.

## Scope
Entities from the brief: NATIONAL_ID, IBAN, CARD, ACCOUNT, CIF, PHONE (+20), PERSON, ADDRESS, EMAIL, AMOUNT. **Open questions (need your/Pianat.ai decision, not assumed):** Is AMOUNT considered PII or just 'sensitive financial info'? Are landlines in scope for PHONE? Are honorifics part of PERSON spans? What address granularity counts? Are OTPs/PINs/CVV in scope (they are credentials, DPL 5 strips them)? How are partially masked numbers (e.g. `4111 **** **** 1111`) labelled?

## Technical background
A taxonomy turns 'PII' into measurable categories. Good definitions state: what the entity IS, what it is NOT (hard negatives), the span boundary rules (does the span include the currency? the '+20'? spaces and hyphens?), and any machine-checkable validation (Egyptian national ID structure, IBAN mod-97 checksum, Luhn for cards, +20 mobile prefixes). Egyptian specifics: Arabic-Indic digits, mixed Arabic/Latin tokens, Franco-Arabic transliteration, and name variants.

## Required inputs
Sprint brief; official format references for each identifier (to be gathered and cited - not invented); sample de-identified messages from Pianat.ai if available (**not yet provided**); the DPL 1 toy decisions (see `docs/decisions/`) as a starting point only.

## Expected outputs
`taxonomy/entities.md` + machine-readable `taxonomy/entities.yaml` (supersedes `configs/entities.yaml` placeholders); `examples/` with positive/negative/edge examples per entity; `annotation_guidelines/guidelines.md` (versioned).

## Implementation steps
1. Collect authoritative format specs per identifier (cite URLs). 2. Draft definition, span rules, validation rule and 5+ examples (incl. dialect variants) per entity. 3. List hard negatives and ambiguous cases (e.g. account vs CIF vs national ID digits). 4. Review with a teammate/domain expert. 5. Freeze v1.0 and tag it - DPL 3 annotation starts only after the freeze. 6. Update `shared/schemas/labels.py` if labels change.

## Dependencies (software)
Python 3.10+, PyYAML (for the machine-readable taxonomy).

## Acceptance criteria
Every entity has definition, span-boundary rules, validation rule (or an explicit 'none'), >=5 examples, >=3 hard negatives. Guidelines reviewed by a second person. Version frozen and tagged. All open questions above resolved in writing.

## Testing and validation
A script (to be added) that checks every example in `examples/` against the entity's validation rule and the span convention using `shared/data_utils/spans.py`.

## Dependencies on other DPLs
**Needed by:** DPL 3 (annotation), 4 (regex rules/checksums), 5 (generator), 6 (labels), 7. **Needs:** nothing upstream (DPL 1 only informs conventions).

## Deliverables
Taxonomy v1.0, annotation guidelines v1.0, examples, validation-rule spec.

## Current implementation status
**DRAFT v0.1.** Written: `taxonomy/entities.md|yaml`, `taxonomy/open_questions.md` (12 decisions pending), 89 validated examples, `annotation_guidelines/guidelines.md`, validators in `shared/data_utils/validators.py`, checker scripts. **Not done:** senior review, resolution of open questions, freeze/tag v1.0. See `DELIVERABLES.md`.
