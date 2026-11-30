# Architecture

All systems (rules, Presidio, GLiNER, LLM, encoder, LoRA-LLM) must emit the **same prediction format** so a single harness
(`shared/metrics/span_metrics.py`) scores them:

```json
{"entities": [{"text": "...", "start": 0, "end": 5, "label": "PERSON"}]}
```

* `shared/schemas/labels.py` - label and dialect registry (single source of truth in code; `configs/entities.yaml` documents them).
* `shared/data_utils/spans.py` - span validation and digit-script helpers; `checksums.py` - Luhn (IBAN mod-97 / national-ID rules are added in DPL 2/4).
* `shared/metrics/span_metrics.py` - exact-span and text-match P/R/F1, per entity and dialect, JSON/span validity.
* Each `dpl_XX_*` folder owns its code, configs, results and reports; cross-DPL imports go through `shared/` only.

Candidate final architecture (to be decided in DPL 7, not a decision yet): checksum-validated rules for structured IDs + a learned model for names/addresses, merged by an overlap-resolution policy.
