# Claude API demo on fake PII data / تجربة Claude API على داتا PII وهمية

**Status / الحالة:** early prototype (code written and tested **offline only**; the real API call has **not** been run - it needs your key and internet).
It is *not* the official DPL 4 baseline; it is a learning exercise that later becomes the starting point of `dpl_04_baselines/llm_zero_shot/`.

## What it does / بيعمل إيه
1. Reads fake sentences (default: DPL 1 test split, first 10). 2. Sends each to Claude with a system prompt (labels + rules).
3. Claude returns `{"entities":[{"text","label"}]}` (**no offsets**). 4. Our code finds the offsets (`locate_spans`) - LLMs count characters badly.
5. Scores against the gold with the shared metrics (exact-span and text-match F1).

بالعربي: بنبعت جمل وهمية لـ Claude، هو بيرجّع الكيانات كنص بس، واحنا بنحسب أماكنها بالكود، وبعدين بنقارن بالإجابة الصح.

## Where it lives / ليه هنا
`dpl_04_baselines/llm_zero_shot/` = DPL 4's "Large LLM zero-shot" baseline. Keep this demo here so the final baseline reuses it.
**Rules:** (1) fake/synthetic data only - enforced by the `--confirm-synthetic` flag (see `docs/data_security.md`); (2) the key lives in `.env` or Colab Secrets, never in code; (3) check with the senior before sending anything real or before using an external API in the sprint.

## Run locally / تشغيل محلي
```bash
pip install anthropic
export ANTHROPIC_API_KEY=...            # never commit it
python dpl_04_baselines/llm_zero_shot/claude_demo/claude_pii_demo.py --dry-run --n 10          # offline plumbing test (not Claude!)
python dpl_04_baselines/llm_zero_shot/claude_demo/claude_pii_demo.py --n 10 --confirm-synthetic  # real call
# optional: CLAUDE_MODEL=<model name> or --model <name>  (default claude-haiku-5-5; verify against Anthropic's model list)
```
## Run in Colab / تشغيل في Colab
Open `claude_demo_colab.ipynb`, add `ANTHROPIC_API_KEY` in Colab *Secrets* (key icon), run cells in order.

## Caveats / تنبيهات
* `--dry-run` returns the gold answers, so its F1 = 1.0 by construction - it only proves the plumbing works.
* The default model name and the SDK call shape (`client.messages.create`) should be checked against the current Anthropic docs; they were not re-verified here.
* Results on 10 template-based sentences say little about real performance; use more samples (`--n 120`) and read the errors.
* Cost/latency are not measured by this script (DPL 4 will add them).
