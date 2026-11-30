# Sprint Tracker - PII Sprint 1

Legend: NOT_STARTED / IN_PROGRESS / IMPLEMENTED_NOT_RUN / DONE / BLOCKED. Update this file in every PR.
**Ownership and dates are not known to the repo author - fill in.**

| DPL | Task | Owner | Status | Depends on | Key deliverables | Blockers / open questions |
|---|---|---|---|---|---|---|
| 1 | LoRA & LLaMA-Factory prep (Full FT vs LoRA toy experiment) | _TBD_ | IMPLEMENTED_NOT_RUN | - | guide, glossary, synthetic data + generator, configs, Colab notebook, report script | Run notebook on a GPU; confirm model choice; confirm decoy-entity decision |
| 2 | PII taxonomy | _TBD_ | NOT_STARTED | - | taxonomy v1.0, guidelines, examples | AMOUNT = PII? landlines? honorifics? address granularity? |
| 3 | Eval dataset (~1,500) | _TBD_ | NOT_STARTED | 2 | frozen eval set, IAA report | Sentence sourcing, annotators, tool, IAA metric |
| 4 | Baselines | _TBD_ | NOT_STARTED | 2, 3 | 4 baselines + metrics + latency | What is Bayanat? LLM provider/budget? GLiNER checkpoint? |
| 5 | Training data | _TBD_ | NOT_STARTED | 2, 3, 1 | generator, cleaned Bayanat/SITR splits | Bayanat/SITR access + licence; secret definition |
| 6 | Model training | _TBD_ | NOT_STARTED | 5, 3, 1 | encoder + LoRA LLM | Model choices, compute |
| 7 | Comparison & architecture | _TBD_ | NOT_STARTED | 4, 6 | final report + ADR | Decision criteria |

## DPL 1 checklist
- [x] Dataset generator, schema, validation, conversion (tested locally)
- [x] Unit tests (30 passing locally)
- [x] LLaMA-Factory configs (full / LoRA / low-memory alternative)
- [x] Notebook written and syntax-checked
- [ ] Notebook executed on a Colab GPU (**untested**)
- [ ] Results report generated from real outputs
- [ ] Pin dependency versions from the first successful run
