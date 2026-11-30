# Google Colab guide (DPL 1)

1. Get the repo onto GitHub (see `github_setup.md`) - or choose `REPO_SOURCE="upload"` and upload a zip.
2. Open Colab -> *File -> Upload notebook* -> `dpl_01_lora_prep/notebooks/dpl01_full_vs_lora_colab.ipynb`, or *File -> Open notebook -> GitHub* and paste the repo URL.
3. *Runtime -> Change runtime type -> T4 GPU*.
4. Edit the settings cell (`REPO_URL`, optionally `RUN_FULL_FT`/`RUN_LORA`), then **run cells one by one**; read each output before continuing.
5. After installing LLaMA-Factory Colab may request a restart: restart, then re-run from the top (cells are idempotent).
6. If a training cell prints `FAILED_RESOURCE_LIMIT`, follow `docs/troubleshooting.md`; do not continue as if it succeeded.
7. Section 9 zips `results/`; set `SAVE_TO_DRIVE=True` or download the zip. Colab disk is wiped when the runtime ends.
8. Copy the *small* result files into your local clone's `dpl_01_lora_prep/results/` and commit them on a branch.
**Free-tier notes:** sessions can disconnect; GPU availability varies. If you get a different GPU, the notebook picks the profile from detected VRAM.
