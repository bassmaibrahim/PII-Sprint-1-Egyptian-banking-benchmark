# Glossary (EN / عربي)

| Term | Meaning | بالعربي |
|---|---|---|
| Token | sub-word unit the model reads | وحدة نصية صغيرة (جزء من كلمة) |
| Parameter / weight | learned number in the network | رقم متعلَّم داخل الشبكة |
| Pre-training | training on huge raw text | التدريب الأولي على نصوص ضخمة |
| SFT | supervised fine-tuning on (prompt, answer) pairs | تدريب موجَّه على أمثلة سؤال/إجابة |
| Instruction-tuned | model trained to follow instructions | نموذج متدرّب على اتباع التعليمات |
| Full fine-tuning | update all parameters | تحديث كل الأوزان |
| LoRA | train small low-rank update matrices, freeze base | تدريب مصفوفات صغيرة مع تجميد الأصل |
| Rank (r) | inner size of the LoRA matrices | رتبة المصفوفتين (سعة التعديل) |
| Alpha (α) | LoRA scaling numerator; scale = α/r | معامل تكبير التعديل |
| Adapter | saved LoRA weights | ملف التعديل المنفصل |
| Merge | fold adapter into base weights | دمج التعديل في النموذج الأصلي |
| PEFT | parameter-efficient fine-tuning | ضبط دقيق بكفاءة المعاملات |
| Quantization | store weights in fewer bits | تقليل دقة تخزين الأوزان |
| QLoRA | LoRA on a 4-bit quantized base | LoRA فوق نموذج مضغوط 4-bit |
| fp16 / bf16 | 16-bit float formats | صيغ عشرية 16 بت |
| Gradient | direction/size to change a weight | اتجاه وحجم تعديل الوزن |
| Optimizer (AdamW) | algorithm applying updates | خوارزمية تحديث الأوزان |
| Optimizer state | per-parameter running stats (m, v) | إحصاءات الأوزان داخل الـ optimizer |
| Epoch | one pass over training data | دورة كاملة على البيانات |
| Batch / accumulation | examples per step / steps summed before update | حجم الدفعة / تجميع التدرجات |
| Learning rate / warmup | step size / gradual ramp-up | معدل التعلم / الإحماء |
| Gradient checkpointing | recompute activations to save memory | إعادة حساب التنشيطات لتوفير الذاكرة |
| VRAM | GPU memory | ذاكرة كارت الشاشة |
| OOM | out-of-memory error | نفاد الذاكرة |
| Chat template | text format with roles (system/user/assistant) | قالب المحادثة |
| Span | (start, end) character range of an entity | مدى الكيان في النص |
| Exact-span match | label + start + end all equal | تطابق تام للمدى |
| Text match | label + entity string equal, offsets ignored | تطابق النص دون المواقع |
| Overfitting | memorising training data, poor on new data | حفظ بدل التعميم |
| Data leakage | test info present in training | تسرّب بيانات الاختبار للتدريب |
| Franco-Arabic | Arabic written in Latin letters/digits (e.g. 7esab) | عربيزي |
