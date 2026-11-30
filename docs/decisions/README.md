# Decision log (ADRs)

| # | Decision | Status |
|---|---|---|
| 0001 | DPL 1 base model = `Qwen/Qwen2.5-0.5B-Instruct` | **Proposed** - confirm |
| 0002 | Offset convention = code points, 0-based, end-exclusive | Proposed (from brief) |
| 0003 | DPL 1 treats tracking numbers, vouchers, dates, branch codes, percentages as NON-entities | **Proposed - toy only; DPL 2 decides the real policy** |
| 0004 | Evaluate LLM outputs with both exact-span and text-match metrics | Proposed |
| 0005 | Pinning of transformers/peft/trl/torch deferred until a successful Colab run records working versions | Proposed |
