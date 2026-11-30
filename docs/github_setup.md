# Connecting the project to GitHub and Colab

```bash
cd egyptian-banking-pii-benchmark
git init -b main
git add . && git status          # review: no .env, no data/raw, no checkpoints
git commit -m "chore: initial sprint scaffold and DPL 1"
git remote add origin git@github.com:<org-or-user>/egyptian-banking-pii-benchmark.git
git push -u origin main
```
Workflow: one branch per DPL (`dpl01-lora-prep`), small PRs, `SPRINT_TRACKER.md` + READMEs updated in the same PR, tests passing.
**Private repo in Colab:** create a fine-grained read-only token, store it in Colab *Secrets*, and clone with it from `google.colab.userdata` - never paste tokens into notebook cells.
**Committing results:** `results/<run>/{metrics.json,*.csv,predictions.jsonl,training_summary.json,param_counts.json,run_status.json,config_used.yaml}` and `reports/training_results.md` only. Never `outputs/`, adapters or checkpoints (policy: `docs/data_security.md`). Check that `git diff --stat` shows no large files before pushing.
