# DPL 2 - deliverables checklist (what to hand to the senior)

| # | Deliverable | File | Status | Your action |
|---|---|---|---|---|
| 1 | Taxonomy (human-readable) | `taxonomy/entities.md` | DRAFT v0.1 | Read fully; challenge every [PROPOSAL] |
| 2 | Taxonomy (machine-readable) | `taxonomy/entities.yaml` | DRAFT v0.1 | Keep in sync with #1 |
| 3 | Open decisions | `taxonomy/open_questions.md` | 12 questions | **Take to the senior; record answers** |
| 4 | Examples + hard negatives + edge cases | `examples/examples.jsonl`, `examples/examples_catalog.md` | 89 examples, validated | Add real-world-style cases after review (keep synthetic) |
| 5 | Validation rules (code) | `shared/data_utils/validators.py` + tests | done, tested | Extend after OQ-02/05 |
| 6 | Annotation guidelines | `annotation_guidelines/guidelines.md` | DRAFT v0.1 | Update after decisions; bump to 1.0 |
| 7 | Example checker | `scripts/validate_taxonomy_examples.py` | done | Run before every commit |
| 8 | ADRs for each decision | `docs/decisions/` | none yet | One ADR per resolved OQ |
| 9 | Freeze | git tag `taxonomy-v1.0` | **not done** | Only after review + OQ answers |

## Steps for you
1. `python dpl_02_pii_taxonomy/scripts/build_examples.py && python dpl_02_pii_taxonomy/scripts/validate_taxonomy_examples.py`
2. Read `entities.md`, then `open_questions.md`; prepare your own opinion on OQ-01..OQ-12.
3. Ask for authoritative sources (Civil Status, CBE, NTRA, bank formats) and any real de-identified samples (OQ-12).
4. After the review: edit decisions into the files, rebuild examples, tag v1.0.
