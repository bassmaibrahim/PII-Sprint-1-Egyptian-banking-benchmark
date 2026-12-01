#!/usr/bin/env python3
"""Tiny Claude-API PII extraction demo on FAKE data (early prototype for DPL 4; NOT the official baseline).

تجربة صغيرة: بنبعت جمل فيها PII وهمية لـ Claude API ونقارن الناتج بالإجابة الصح.
Every code line has an English + Arabic comment (EN | AR).
"""
from __future__ import annotations  # EN: allow modern type hints | AR: تسمح بكتابة أنواع البيانات الحديثة

import argparse  # EN: read command-line options | AR: قراءة اختيارات سطر الأوامر
import json  # EN: read/write JSON | AR: قراءة وكتابة JSON
import os  # EN: read environment variables (API key) | AR: قراءة متغيرات البيئة (مفتاح الـ API)
import sys  # EN: edit import path, exit codes | AR: تعديل مسار الاستيراد وأكواد الخروج
from pathlib import Path  # EN: file paths | AR: التعامل مع مسارات الملفات

REPO_ROOT = Path(__file__).resolve().parents[3]  # EN: repo root (3 levels up) | AR: جذر الـ repo (3 مستويات لفوق)
sys.path.insert(0, str(REPO_ROOT))  # EN: so `shared` can be imported | AR: عشان نقدر نستورد shared
from shared.metrics.span_metrics import evaluate, parse_prediction  # EN: our shared scorer | AR: دوال التقييم المشتركة

DEFAULT_MODEL = os.environ.get("CLAUDE_MODEL", "claude-haiku-5-5")  # EN: cheap/fast model; check Anthropic docs for current names | AR: موديل رخيص وسريع (راجع الـ docs لأسماء الموديلات الحالية)
DEFAULT_DATA = REPO_ROOT / "dpl_01_lora_prep" / "data" / "test.jsonl"  # EN: fake test sentences from DPL 1 | AR: جمل اختبار وهمية من DPL 1
LABELS = "NATIONAL_ID, IBAN, CARD, ACCOUNT, CIF, PHONE, PERSON, ADDRESS, EMAIL, AMOUNT"  # EN: allowed labels | AR: الـ labels المسموحة

SYSTEM_PROMPT = (  # EN: instructions sent with every request | AR: التعليمات اللي بتتبعت مع كل طلب
    "You extract PII from Egyptian banking messages (Egyptian Arabic, MSA, English, Franco-Arabic). "  # EN: role | AR: الدور
    f"Allowed labels: {LABELS}. "  # EN: list labels | AR: قائمة الـ labels
    'Reply with ONLY JSON: {"entities": [{"text": "<exact substring>", "label": "<LABEL>"}]}. '  # EN: output format | AR: شكل الإجابة
    "Copy each entity text exactly as written, keep digits as written, no offsets, no explanations. "  # EN: exact copy, no offsets | AR: انسخ النص بالظبط وبدون مواقع
    "Do NOT label tracking/voucher/order numbers, dates, percentages or branch codes. "  # EN: negatives | AR: حاجات مش PII
    'If there is no PII reply {"entities": []}.'  # EN: empty case | AR: لو مفيش PII
)


def locate_spans(text: str, entities: list[dict]) -> list[dict]:
    """Turn {text,label} into {text,label,start,end} by searching the text. | AR: بنحسب المواقع بالكود لأن الموديل وحش في عدّ الحروف"""
    spans, cursor = [], 0  # EN: result list + search start | AR: القائمة الناتجة ونقطة بداية البحث
    for ent in entities:  # EN: loop over model entities | AR: لفّ على الكيانات اللي رجعها الموديل
        value = str(ent.get("text", ""))  # EN: entity string | AR: نص الكيان
        start = text.find(value, cursor) if value else -1  # EN: look after the previous span first | AR: دوّر بعد آخر كيان
        if start == -1 and value:  # EN: not found ahead -> search from the beginning | AR: مش لاقيه قدام فدوّر من الأول
            start = text.find(value)  # EN: first occurrence | AR: أول ظهور
        if start == -1:  # EN: still missing -> model invented text, drop it | AR: لو لسه مش موجود الموديل اخترعه فنتجاهله
            continue  # EN: skip | AR: تخطّى
        end = start + len(value)  # EN: exclusive end | AR: النهاية (مش شاملة)
        spans.append({"text": value, "start": start, "end": end, "label": ent.get("label")})  # EN: store span | AR: خزّن الـ span
        cursor = end  # EN: continue after it | AR: كمّل بعده
    return spans  # EN: return spans | AR: رجّع النتيجة


def make_client(dry_run: bool, gold_by_text: dict[str, list[dict]]):
    """Real Anthropic client, or an offline fake one for testing. | AR: عميل حقيقي أو وهمي للتجربة بدون إنترنت"""
    if dry_run:  # EN: offline mode | AR: وضع بدون إنترنت
        return FakeClient(gold_by_text)  # EN: no API call, no cost | AR: من غير أي استدعاء ولا تكلفة
    import anthropic  # EN: imported here so dry-run needs no package | AR: بنستورده هنا عشان الوضع الوهمي مايحتاجوش
    key = os.environ.get("ANTHROPIC_API_KEY")  # EN: key from environment, never from code | AR: المفتاح من البيئة مش من الكود
    if not key:  # EN: stop with a clear message | AR: وقف برسالة واضحة
        raise SystemExit("ANTHROPIC_API_KEY is not set (Colab: add it in Secrets, then see the notebook).")  # EN/AR: المفتاح ناقص
    return anthropic.Anthropic(api_key=key)  # EN: create client | AR: أنشئ العميل


class FakeClient:  # EN: offline stand-in that mimics client.messages.create | AR: بديل وهمي بيقلّد الـ API
    def __init__(self, gold_by_text):  # EN: remember gold answers | AR: احفظ الإجابات الصح
        self.gold = gold_by_text  # EN: text -> entities | AR: النص -> الكيانات
        self.messages = self  # EN: expose .messages.create | AR: عشان الاستدعاء يشبه الحقيقي

    def create(self, model, max_tokens, system, messages):  # EN: same call shape as the real API | AR: نفس شكل الاستدعاء الحقيقي
        ents = self.gold.get(messages[0]["content"], [])  # EN: look up gold for this text | AR: هات الإجابة الصح للنص ده
        payload = json.dumps({"entities": [{"text": e["text"], "label": e["label"]} for e in ents]}, ensure_ascii=False)  # EN: JSON like Claude would send | AR: JSON زي اللي Claude هيرجّعه
        return type("R", (), {"content": [type("B", (), {"text": payload})()]})()  # EN: minimal response object | AR: كائن رد بسيط


def ask_claude(client, model: str, text: str) -> str:
    """Send one sentence, return the raw reply text. | AR: ابعت جملة واحدة وارجع نص الرد"""
    resp = client.messages.create(  # EN: the actual API call | AR: استدعاء الـ API الفعلي
        model=model,  # EN: which Claude model | AR: أنهي موديل
        max_tokens=512,  # EN: reply length limit | AR: أقصى طول للرد
        system=SYSTEM_PROMPT,  # EN: instructions | AR: التعليمات
        messages=[{"role": "user", "content": text}],  # EN: the sentence to analyse | AR: الجملة المطلوب تحليلها
    )  # EN: end of call | AR: نهاية الاستدعاء
    return "".join(b.text for b in resp.content if getattr(b, "text", None))  # EN: join text blocks | AR: اجمع أجزاء النص


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)  # EN: define options | AR: عرّف الاختيارات
    ap.add_argument("--data", type=Path, default=DEFAULT_DATA)  # EN: input JSONL (fake data only) | AR: ملف الجمل (وهمية بس)
    ap.add_argument("--n", type=int, default=10)  # EN: how many sentences | AR: عدد الجمل
    ap.add_argument("--model", default=DEFAULT_MODEL)  # EN: Claude model name | AR: اسم الموديل
    ap.add_argument("--out", type=Path, default=Path("claude_demo_predictions.jsonl"))  # EN: output file | AR: ملف الناتج
    ap.add_argument("--dry-run", action="store_true")  # EN: offline test without API | AR: تجربة بدون API
    ap.add_argument("--confirm-synthetic", action="store_true")  # EN: you confirm the data is fake | AR: بتأكد إن الداتا وهمية
    args = ap.parse_args()  # EN: parse | AR: اقرأ الاختيارات
    if not args.dry_run and not args.confirm_synthetic:  # EN: safety gate (data_security.md) | AR: بوابة أمان
        raise SystemExit("Refusing to send data to an external API without --confirm-synthetic (fake data only).")  # EN/AR: ممنوع من غير تأكيد
    rows = [json.loads(l) for l in args.data.read_text(encoding="utf-8").splitlines() if l.strip()][: args.n]  # EN: load first n rows | AR: حمّل أول n صف
    client = make_client(args.dry_run, {r["text"]: r["entities"] for r in rows})  # EN: build client | AR: كوّن العميل
    raws, out_rows = [], []  # EN: collect replies | AR: اجمع الردود
    for r in rows:  # EN: one request per sentence | AR: طلب لكل جملة
        raw = ask_claude(client, args.model, r["text"])  # EN: call Claude | AR: كلّم Claude
        parsed, _ = parse_prediction(raw)  # EN: parse JSON (tolerates ```json fences) | AR: حلّل الـ JSON
        spans = locate_spans(r["text"], parsed or [])  # EN: add offsets ourselves | AR: ضيف المواقع بالكود
        raws.append(json.dumps({"entities": spans}, ensure_ascii=False))  # EN: scorer input | AR: مدخل التقييم
        out_rows.append({"id": r.get("id"), "dialect": r.get("dialect"), "text": r["text"], "gold": r["entities"], "claude_raw": raw, "predicted": spans})  # EN: save row | AR: احفظ الصف
    metrics = evaluate([{"text": r["text"], "entities": r["entities"], "dialect": r.get("dialect", "?")} for r in rows], raws)  # EN: score vs gold | AR: قارن بالإجابة الصح
    args.out.write_text("\n".join(json.dumps(o, ensure_ascii=False) for o in out_rows) + "\n", encoding="utf-8")  # EN: write results | AR: اكتب النتايج
    banner = "DRY RUN (no Claude was called)" if args.dry_run else f"model={args.model}"  # EN: label the run honestly | AR: وضّح نوع التشغيل
    print(f"{banner} | n={len(rows)} | exact F1={metrics['exact']['micro']['f1']:.3f} | text F1={metrics['text']['micro']['f1']:.3f}")  # EN: summary | AR: ملخص
    return 0  # EN: success | AR: نجاح


if __name__ == "__main__":  # EN: run only when executed directly | AR: يشتغل بس لما نشغّل الملف مباشرة
    raise SystemExit(main())  # EN: exit with main's code | AR: اخرج بكود main
