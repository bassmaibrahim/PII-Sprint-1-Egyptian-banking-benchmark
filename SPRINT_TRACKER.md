# Sprint Tracker - PII Sprint 1

Legend: NOT_STARTED / IN_PROGRESS / IMPLEMENTED_NOT_RUN / DONE / BLOCKED. Update this file in every PR.
**Ownership and dates are not known to the repo author - fill in.**

| DPL | Task | Owner | Status | Depends on | Key deliverables | Blockers / open questions |
|---|---|---|---|---|---|---|
| 1 | LoRA & LLaMA-Factory prep (Full FT vs LoRA toy experiment) | _TBD_ | IMPLEMENTED_NOT_RUN | - | guide, glossary, synthetic data + generator, configs, Colab notebook, report script | Run notebook on a GPU; confirm model choice; confirm decoy-entity decision |
| 2 | PII taxonomy | _TBD_ | DRAFT_V0.1 (awaiting review) | - | taxonomy v1.0, guidelines, examples | 12 open questions in `dpl_02_pii_taxonomy/taxonomy/open_questions.md` (AMOUNT=PII? ID check digit? landlines? honorifics? address granularity?...) |
| 3 | Eval dataset (~1,500) | _TBD_ | NOT_STARTED | 2 | frozen eval set, IAA report | Sentence sourcing, annotators, tool, IAA metric |
| 4 | Baselines | _TBD_ | NOT_STARTED | 2, 3 | 4 baselines + metrics + latency | What is Bayanat? LLM provider/budget? GLiNER checkpoint? |
| 5 | Training data | _TBD_ | NOT_STARTED | 2, 3, 1 | generator, cleaned Bayanat/SITR splits | Bayanat/SITR access + licence; secret definition |
| 6 | Model training | _TBD_ | NOT_STARTED | 5, 3, 1 | encoder + LoRA LLM | Model choices, compute |
| 7 | Comparison & architecture | _TBD_ | NOT_STARTED | 4, 6 | final report + ADR | Decision criteria |

## DPL 1 checklist
- [x] Dataset generator, schema, validation, conversion (tested locally)
- [x] Unit tests (42 passing locally)
- [x] LLaMA-Factory configs (full / LoRA / low-memory alternative)
- [x] Notebook written and syntax-checked
- [ ] Notebook executed on a Colab GPU (**untested**)
- [ ] Results report generated from real outputs
- [ ] Pin dependency versions from the first successful run

## DPL 2 checklist
- [x] Taxonomy v0.1 draft (md + yaml), 12 open questions listed
- [x] 89 validated examples (positives, hard negatives, edge cases), validators + tests
- [x] Annotation guidelines v0.1 draft
- [ ] Senior review and answers to open questions
- [ ] ADRs, version 1.0, git tag `taxonomy-v1.0`

## Extras
- [x] Claude API demo on fake data (`dpl_04_baselines/llm_zero_shot/claude_demo/`), offline-tested only; real API call not run
