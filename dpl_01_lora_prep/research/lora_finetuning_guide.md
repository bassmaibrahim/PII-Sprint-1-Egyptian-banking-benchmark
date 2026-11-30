# LoRA, Full Fine-tuning and LLaMA-Factory - a practical guide for Egyptian banking PII

*Audience: junior AI engineer. Each section ends with "In our project" so the theory stays attached to the task.
Short Arabic recaps (بالعربي) are included for the key ideas.*

**Evidence labels:** **[Verified]** = checked against a source during this work (e.g. the Qwen model card, LLaMA-Factory CLI docs/examples).
**[Established]** = standard published result (LoRA/QLoRA papers, HF docs) written from knowledge and *not re-fetched here* - confirm with the URLs in [Sources](#sources).
**[Recommendation]** = engineering judgement; **[Unverified]** = plausible but untested in this repo.

---

## 1. What is an LLM?
A large language model is a neural network (almost always a *decoder-only Transformer*) trained to predict the next **token** given previous tokens. Text is split into tokens (sub-word pieces); each token becomes a vector; stacked layers of attention and feed-forward blocks transform these vectors; a final linear layer gives a probability over the vocabulary. Generation = repeatedly sampling/choosing the next token.
*Our model:* `Qwen2.5-0.5B-Instruct` - 24 layers, 14 query heads / 2 key-value heads (grouped-query attention), tied embeddings, **0.49B parameters** [Verified: model card].
*In our project:* the model never "sees" characters or offsets, only tokens - which is why **character offsets are hard for LLMs** (Section 20).

## 2. Base vs instruction-tuned models
* **Base model:** only pre-trained on raw text; continues text, doesn't reliably follow instructions.
* **Instruction-tuned (chat) model:** further trained (SFT, often + preference tuning) on (instruction -> answer) pairs and a chat template with roles (system/user/assistant).
*In our project:* we start from the *Instruct* variant: it already follows "answer in JSON" style prompts, so fine-tuning measures what **domain data adds** rather than teaching chat format from scratch. Qwen2.5 advertises improved structured/JSON output [Verified: model card].

## 3. What is fine-tuning?
Continuing training of a pre-trained model on a smaller, task-specific dataset so its weights shift toward that task. Same loss (next-token cross-entropy), same optimizer; different data. The pre-trained weights are the *initialisation*.

## 4. Pre-training vs supervised fine-tuning (SFT)
| | Pre-training | SFT |
|---|---|---|
| Data | trillions of tokens, raw web/books/code | thousands of curated (prompt, response) pairs |
| Loss on | every token | usually **only the response tokens** (prompt masked) |
| Cost | weeks on large clusters | minutes-hours on one GPU |
| Goal | general language/knowledge | behaviour/format/task skill |
*In our project:* SFT on 600 synthetic messages -> JSON entity lists. LLaMA-Factory masks the prompt so the loss is computed on the JSON answer [Established; verify in logs/source for your version].

## 5. Full fine-tuning: how gradients and the optimizer update parameters
For every training step: forward pass -> loss `L` -> backward pass computes the gradient `g = dL/dθ` for **every** parameter θ -> optimizer updates. With **AdamW**:

```
m = β1·m + (1-β1)·g              # running mean of gradients   (1st moment)
v = β2·v + (1-β2)·g²             # running mean of squared grads (2nd moment)
θ = θ - lr · m̂ / (√v̂ + ε) - lr·λ·θ     # λ = weight decay
```
Per parameter you must hold: the weight, the gradient, `m` and `v`. In fp32 that is **4 + 4 + 4 + 4 = 16 bytes/parameter** (mixed-precision schemes shuffle this but land in the same range). For 0.494B parameters: ≈ 7.4 GiB *before activations* [computed by `scripts/estimate_memory.py`; an estimate].
*In our project:* this is why full FT is the tight experiment on a 16 GB T4, and why its learning rate must be small (1e-5): every weight can move and a large step can destroy pre-trained knowledge ("catastrophic forgetting").

## 6. LoRA and low-rank matrices
**Idea** [Established: Hu et al., 2021]: the *change* ΔW needed to adapt a layer has low "intrinsic rank". Freeze the pre-trained `W ∈ R^{d×k}` and learn ΔW as a product of two thin matrices:

```
W' = W + ΔW = W + (α/r) · B · A        B ∈ R^{d×r},  A ∈ R^{r×k},  r << min(d,k)
h  = W'x = Wx + (α/r) · B(Ax)
```
`A` is initialised randomly (Gaussian/Kaiming), `B` to **zeros** => ΔW = 0 at the start, so training begins exactly at the pre-trained model.

**Numbers for our model** (hand-computed from the config in the model card: hidden 896, 14 heads, 2 KV heads => k/v projections are 896->128; intermediate size 4864 is [Unverified - confirm in the notebook, which counts real parameters]):
* `q_proj` 896×896 = 802,816 weights. LoRA r=16 trains 16·(896+896) = **28,672** (3.6% of that matrix).
* All linear layers × 24 layers ≈ **8.8 M** trainable parameters ≈ **1.8%** of 494 M. The notebook prints the *measured* value.

**Intuition (بالعربي):** بدل ما نعدّل المصفوفة الكبيرة كلها، بنثبّتها ونضيف عليها "تصحيح" صغير مكوّن من مصفوفتين رفيعتين. التصحيح ده هو اللي بيتدرّب، وبيحتاج ذاكرة أقل بكتير.

## 7. Mathematical intuition
* A rank-`r` matrix has only `r(d+k)` free numbers instead of `dk`. If useful adaptations lie near a low-dimensional subspace, small `r` suffices.
* Gradients and optimizer states exist **only for A and B**, so memory for grads+Adam drops from `~12 bytes × 494M` to `~12 bytes × 8.8M` (~0.1 GB).
* At inference you may **merge**: `W ← W + (α/r)BA` => no extra latency; or keep the adapter separate and swap tasks.
* LoRA is *less* expressive than full FT; for small, narrow tasks like ours it often matches it - **the experiment tests this claim, it is not assumed**.

## 8. Rank (r), alpha, dropout
* **r (rank):** capacity of the update. Larger r = more parameters/expressivity, more memory, higher overfit risk. We use 16 [Recommendation; typical 8-64].
* **alpha (α):** scaling factor; effective scale = α/r. With α=2r (our 32/16) the update has scale 2. Changing r while keeping α/r constant keeps the update magnitude comparable [Established heuristic].
* **dropout:** applied on the LoRA path input as regularisation; 0.05 small and common.
* **target modules:** which linear layers get adapters. `lora_target: all` = all linear layers (q,k,v,o,gate,up,down). Attention-only is cheaper; all-linear is usually better.

## 9. PEFT - why it matters
*Parameter-Efficient Fine-Tuning* = adapt a model by training a **small number of extra/selected parameters** (LoRA, prefix/prompt tuning, adapters, IA³...). Benefits: fits small GPUs, tiny artifacts (tens of MB), many task adapters on one base, less forgetting. Hugging Face's **PEFT** library implements these (`get_peft_model`, `PeftModel.from_pretrained`) and LLaMA-Factory uses it under the hood [Established].
*In our project:* DPL 6 trains a 1-3B model; full FT would not fit one modest GPU, so PEFT is the realistic path - DPL 1 builds the intuition.

## 10. Quantization: 8-bit / 4-bit
Storing weights with fewer bits: fp32 (4 B) -> fp16/bf16 (2 B) -> int8 (1 B) -> 4-bit (0.5 B). Saves memory, may cost accuracy. **Post-training quantization** of a frozen model is fine for inference and for *frozen* base weights during PEFT. Quantizing a model you want to *train in full* is not meaningful (gradients need precision).
* **fp16 vs bf16:** both 16-bit; bf16 has fp32's range (stable), fp16 has more precision but can overflow. **T4 GPUs support fp16 but not bf16**; A100/L4 support bf16 [Established]. Qwen weights are stored in bf16 [Verified] - running them in fp16 on a T4 usually works but overflow/NaN is a known risk class [Unverified for this model; watch for NaN loss].

## 11. QLoRA vs LoRA
**QLoRA** [Established: Dettmers et al., 2023] = load the frozen base in **4-bit NF4** (+ double quantization, paged optimizers) and train LoRA adapters in higher precision. Cuts base-model memory ~4×, enabling e.g. 7B+ on one 16-24 GB GPU, at some accuracy/speed cost.
**LoRA** (ours): base kept in fp16, adapters in fp32 - simpler, faster, no bitsandbytes dependency.
*In our project:* a 0.5B model fits easily in fp16, so plain LoRA is the fair comparison to full FT. QLoRA becomes relevant for 3B+ on small GPUs (DPL 6).

## 12. Adapters
The trained LoRA matrices saved separately (`adapter_model.safetensors` + `adapter_config.json`, tens of MB). To use: load base model + adapter (`PeftModel.from_pretrained`), or **merge** into the base (`llamafactory-cli export`). A full fine-tune instead produces a complete new checkpoint (~1 GB at fp16 for 0.5B; the notebook measures it).

## 13. LLaMA-Factory
An open-source framework for fine-tuning many LLM families with a CLI/YAML interface (SFT, DPO, PPO...; full/freeze/LoRA/QLoRA; many datasets/templates) [Verified: repo examples use `llamafactory-cli train <yaml>`]. Why we use it: reproducible YAML configs, built-in chat templates (`template: qwen`), dataset registry (`dataset_info.json`), logging/loss plots. See `llamafactory_guide.md`.

## 14. Hugging Face Transformers
The library providing models (`AutoModelForCausalLM`), tokenizers, the `Trainer`, and `generate()`. LLaMA-Factory wraps it; our inference script uses it directly so base/full/LoRA share one code path.

## 15. Dataset formatting for instruction tuning
**Alpaca format** (what we use): `{"instruction": ..., "input": ..., "output": ...}`. LLaMA-Factory joins instruction and input into the user turn, wraps with the model's chat template, and trains on `output`. `dataset_info.json` maps column names.
Our target `output` is a JSON string `{"entities":[{"text","start","end","label"},...]}` sorted by `start`, produced and *round-trip validated* (JSON parses; every span equals `text[start:end]`).
**Pitfall - prompt mismatch:** training and inference must render the *same* chat prompt. `run_inference.py --print-prompt` shows ours; compare with LLaMA-Factory's rendering when you first run it [Unverified parity].
**Pitfall - truncation:** if a sample exceeds `cutoff_len`, the JSON is cut and the model learns broken JSON; the notebook asserts max token length < 1024.

## 16. Training parameters (what, why, our value)
| Parameter | Meaning | Our value / reason |
|---|---|---|
| epochs | passes over the data | 3 - small data, enough to learn the format without heavy memorisation |
| per-device batch size | examples per forward/backward | 2 (T4 memory) |
| gradient accumulation | sum gradients over N steps before updating | 8 => **effective batch 16** for both runs |
| learning rate | step size | **full 1e-5**, **LoRA 1e-4** (LoRA tolerates ~10× larger; deliberate, documented difference) |
| warmup | LR ramps up first | 10% of steps - stabilises Adam statistics early |
| weight decay | L2-like regulariser in AdamW | 0.01 |
| LoRA rank / alpha / dropout | see §8 | 16 / 32 / 0.05 |
| sequence length (`cutoff_len`) | max tokens per sample | 1024 (longest sample ≈ much shorter; checked) |
| scheduler | LR decay | cosine |
| precision | fp16 on T4 | `fp16: true` |
Steps per epoch ≈ 600/16 ≈ 38 -> ~113 steps total: **very short training** - treat conclusions as indicative.

## 17. GPU VRAM requirements and bottlenecks
Training memory ≈ **weights + gradients + optimizer states + activations + CUDA context/cache**.
* Activations scale with batch × sequence length × layers; **gradient checkpointing** recomputes them to save memory at ~20-30% more compute.
* The **vocabulary projection** (Qwen vocab ≈ 152k) creates large logits tensors: batch×seq×152k×4 B - a hidden memory hog for small models.
* Fragmentation/caching: `nvidia-smi` shows reserved (cached) memory, an *upper bound* of need.
Details and our estimates: `hardware_requirements.md`.

## 18. Inference before and after fine-tuning
Expect the base model to (a) wrap JSON in markdown fences or prose, (b) invent offsets, (c) miss/hallucinate entities, (d) treat decoy numbers as PII. After SFT we expect valid JSON and correct labels; **offsets may remain imperfect** because the model must count characters in token space. We therefore report **exact-span** and **text-match** metrics side by side.

## 19. Evaluation and overfitting
Metrics (micro-averaged over entities; see `shared/metrics/span_metrics.py`): precision, recall, F1 (exact span and text-match), per entity, per dialect, whole-example exact match, invalid-JSON rate (strict and lenient), span-validity rate (does `text[start:end]` equal the predicted `text`?). Splits are **template-disjoint**, so the test set measures generalisation to *unseen sentence frames*, not memorised templates. Watch the train-vs-eval loss gap and the exact-vs-text F1 gap. With ~120 test examples and some entities <20 occurrences, differences of a few points are noise.

## 20. Limitations and trade-offs (honest list)
1. **Synthetic, template-based data** is far easier and more regular than real messages; high scores here do not imply real-world performance.
2. 0.5B model + ~113 steps: results won't transfer one-to-one to the 1-3B model of DPL 6.
3. Single seed, single run: no variance estimate.
4. Different learning rates for full vs LoRA are intentional (each near its typical regime) but mean the comparison is "reasonable defaults vs reasonable defaults", not an optimised bake-off.
5. LLMs are structurally weak at character offsets; an encoder token classifier (DPL 6a) gets offsets "for free" from token alignment.
6. fp16 on a T4 can be numerically fragile for some models.
7. Peak-memory numbers from `nvidia-smi` include cache (upper bound).

---

## Sources
Distinguish what was fetched in this session (**fetched**) from references to confirm yourself (**to confirm**).
* **fetched** - Qwen2.5-0.5B-Instruct model card: https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct (0.49B params, 24 layers, GQA 14/2, tied embeddings, multilingual incl. Arabic).
* **fetched (mirrors of the official examples)** - LLaMA-Factory `examples/README.md` showing `llamafactory-cli train examples/train_lora/llama3_lora_sft.yaml` and `examples/train_full/llama3_full_sft.yaml`; official repo: https://github.com/hiyouga/LLaMA-Factory
* **to confirm** - LoRA paper: https://arxiv.org/abs/2106.09685
* **to confirm** - QLoRA paper: https://arxiv.org/abs/2305.14314
* **to confirm** - PEFT docs: https://huggingface.co/docs/peft
* **to confirm** - Transformers Trainer/TrainingArguments: https://huggingface.co/docs/transformers/main_classes/trainer
* **to confirm** - bitsandbytes: https://github.com/bitsandbytes-foundation/bitsandbytes
* **to confirm** - AdamW paper (Loshchilov & Hutter): https://arxiv.org/abs/1711.05101
* **to confirm** - Qwen2.5 technical report: https://arxiv.org/abs/2407.10671
