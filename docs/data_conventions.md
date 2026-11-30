# Data conventions

* **Offsets:** `start` zero-based, `end` exclusive, measured in Unicode code points of the exact original string (Python `str` indexing). Do not normalise, trim or re-encode text between annotation and scoring. JavaScript uses UTF-16 units - convert when exporting to JS tools. Combining marks (Arabic diacritics) count as separate code points.
* **Format:** JSONL, UTF-8, `\n` line endings, `ensure_ascii=False`.
* **Entity object:** `{"text","start","end","label"}`, `text == original[start:end]` (checked by `shared.data_utils.spans`).
* **Overlaps:** not allowed within one example (flat annotation).
* **Dialect names:** `egyptian_arabic`, `msa`, `english`, `franco_arabic`. Mixed sentences get the dominant dialect (rule to be refined in DPL 3).
* **Digits:** ASCII and Arabic-Indic digits both occur and are kept as written.
* **Splits:** disjoint by template (synthetic) or by source document (real); leakage check required before any evaluation.
* **IDs:** `<split>-<5 digit index>`.
