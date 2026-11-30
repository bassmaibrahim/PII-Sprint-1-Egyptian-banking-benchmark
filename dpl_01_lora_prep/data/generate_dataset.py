#!/usr/bin/env python3
"""Deterministic synthetic Egyptian banking PII dataset generator (DPL 1).

Everything produced here is FICTIONAL. Safety choices (see docs/data_security.md):
  * NATIONAL_ID: valid-looking structure but governorate code ``00`` (unassigned).
  * IBAN: ``EG00`` + 25 digits. Check digits ``00`` can never be valid (valid: 02-98).
  * CARD: BIN prefix ``0000`` (not issued) + Luhn-valid check digit.
  * PHONE: Egyptian mobile structure, subscriber part starts ``0000`` (assumed unissued; unverified).
  * EMAIL: reserved example.com/.org/.net domains only.
Leakage control: templates are split-disjoint (a template never appears in two splits).

Usage (from repo root):
    python dpl_01_lora_prep/data/generate_dataset.py --seed 42
"""
from __future__ import annotations

import argparse
import hashlib
import json
import random
import re
import sys
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from shared.data_utils.checksums import luhn_check_digit, luhn_valid  # noqa: E402
from shared.data_utils.spans import to_arabic_indic, validate_example  # noqa: E402
from shared.logging.setup import get_logger  # noqa: E402
from shared.schemas.labels import DIALECTS, ENTITY_LABELS  # noqa: E402

LOG = get_logger("generate_dataset")
GENERATOR_VERSION = "1.0.0"

# --------------------------------------------------------------------------- #
# Lexicons (fictional combinations of common names / generic place names)
# --------------------------------------------------------------------------- #
FIRST_AR = ["أحمد", "محمد", "محمود", "مصطفى", "كريم", "عمر", "يوسف", "إسلام", "هاني", "طارق",
            "منى", "سارة", "نهى", "هدى", "ياسمين", "دينا", "فاطمة", "مروة"]
FIRST_EN = ["Ahmed", "Mohamed", "Mahmoud", "Mostafa", "Karim", "Omar", "Youssef", "Islam", "Hany",
            "Tarek", "Mona", "Sara", "Noha", "Hoda", "Yasmine", "Dina", "Fatma", "Marwa"]
LAST_AR = ["حسن", "إبراهيم", "السيد", "عبد الرحمن", "فتحي", "سعد", "عبد الله", "الشريف", "مرسي", "الجمال"]
LAST_EN = ["Hassan", "Ibrahim", "El-Sayed", "Abdelrahman", "Fathy", "Saad", "Abdallah", "El-Sherif",
           "Morsy", "El-Gamal"]

STREETS = [("التحرير", "Tahrir", "el tahrir"), ("الهرم", "El Haram", "el haram"),
           ("فيصل", "Faisal", "faisal"), ("مصطفى النحاس", "Mostafa El Nahas", "mostafa el nahas"),
           ("الجيش", "El Geish", "el geish"), ("جامعة الدول العربية", "Gameat El Dowal", "gam3et el dowal")]
AREAS = [("الدقي", "Dokki", "el dokki"), ("المعادي", "Maadi", "el ma3adi"),
         ("مدينة نصر", "Nasr City", "madinet nasr"), ("الزمالك", "Zamalek", "el zamalek"),
         ("شبرا", "Shubra", "shobra"), ("التجمع الخامس", "Fifth Settlement", "el tagamo3 el khames")]
CITIES = [("القاهرة", "Cairo", "el qahera"), ("الجيزة", "Giza", "el giza"),
          ("الإسكندرية", "Alexandria", "eskendereya")]
EMAIL_DOMAINS = ["example.com", "example.org", "example.net"]

# --------------------------------------------------------------------------- #
# Templates. Slots: entity labels, plus unlabeled decoys (DECOY_*).
# --------------------------------------------------------------------------- #
TEMPLATES: dict[str, dict[str, str]] = {
    "egyptian_arabic": {
        "egy_01": "أنا اسمي {PERSON} ورقم حسابي {ACCOUNT}",
        "egy_02": "ممكن تبعتلي كشف حساب على الايميل {EMAIL} للحساب رقم {ACCOUNT}؟",
        "egy_03": "الكارت بتاعي رقم {CARD} اتسرق وعايز اوقفه",
        "egy_04": "رقمي القومي {NATIONAL_ID} وموبايلي {PHONE} عايز اغير بياناتي",
        "egy_05": "حولت {AMOUNT} على الايبان {IBAN} وماوصلتش",
        "egy_06": "انا ساكن في {ADDRESS} وعايز اطلب كارت جديد",
        "egy_07": "العميل {PERSON} رقم العميل {CIF} طلب قرض بمبلغ {AMOUNT}",
        "egy_08": "ممكن حد يكلمني على {PHONE}؟ باسم {PERSON}",
        "egy_09": "الفرع بيقفل امتى النهارده؟",
        "egy_10": "رقم الشحنة {DECOY14} اتأخرت ليه؟",
        "egy_11": "تم خصم {AMOUNT} من الكارت {CARD} يوم {DECOY_DATE}",
        "egy_12": "سمعت ان الفايدة على الشهادة {DECOY_PCT}، صح؟",
        "egy_13": "رقم الطلب {DECOY16} لسه تحت المراجعة",
        "egy_14": "اسمي {PERSON} والرقم القومي {NATIONAL_ID} والعنوان {ADDRESS}",
        "egy_15": "حط في الحساب {ACCOUNT} مبلغ {AMOUNT} وابعتلي تأكيد على {PHONE}",
        "egy_16": "الايبان بتاعي {IBAN} واسم صاحب الحساب {PERSON}",
        "egy_17": "كود الفرع {DECOY_SHORT} مش بيفتح معايا في التطبيق",
        "egy_18": "كلمني على {PHONE} او ابعتلي ايميل على {EMAIL} بخصوص العميل رقم {CIF}",
        "egy_19": "التطبيق مش راضي يفتح معايا النهارده",
        "egy_20": "عايز اعرف ازاي افتح حساب توفير جديد؟",
    },
    "msa": {
        "msa_01": "أرغب في الاستعلام عن رصيد الحساب رقم {ACCOUNT}",
        "msa_02": "يرجى إرسال إشعار العملية إلى البريد الإلكتروني {EMAIL}",
        "msa_03": "أفيدكم بأن بطاقتي المصرفية رقم {CARD} قد فُقدت، وأرجو إيقافها",
        "msa_04": "الاسم: {PERSON}، الرقم القومي: {NATIONAL_ID}",
        "msa_05": "تم تحويل مبلغ {AMOUNT} إلى الحساب المصرفي الدولي {IBAN}",
        "msa_06": "يقيم العميل {PERSON} في {ADDRESS}",
        "msa_07": "رقم العميل {CIF} مرتبط بالهاتف المحمول {PHONE}",
        "msa_08": "ما هي ساعات عمل الفروع خلال شهر رمضان؟",
        "msa_09": "أود تقديم طلب للحصول على قرض شخصي بقيمة {AMOUNT}",
        "msa_10": "رقم المرجع {DECOY14} الخاص بالطلب قيد المعالجة",
        "msa_11": "قام السيد {PERSON} بإيداع {AMOUNT} في الحساب {ACCOUNT} بتاريخ {DECOY_DATE}",
        "msa_12": "نرجو التواصل مع العميلة {PERSON} على الرقم {PHONE} أو عبر {EMAIL}",
        "msa_13": "بلغت نسبة العائد السنوي {DECOY_PCT} على الشهادات الادخارية",
        "msa_14": "رقم القسيمة {DECOY16} صالح حتى نهاية الشهر",
        "msa_15": "سيتم إرسال البطاقة الجديدة إلى العنوان {ADDRESS}",
        "msa_16": "بيانات المستفيد: {PERSON}، {IBAN}، المبلغ {AMOUNT}",
        "msa_17": "رمز الفرع {DECOY_SHORT} غير متاح حاليا",
        "msa_18": "يرجى تحديث الرقم القومي {NATIONAL_ID} والعنوان {ADDRESS} في سجلاتكم",
        "msa_19": "كيف يمكنني فتح حساب توفير جديد؟",
        "msa_20": "التطبيق المصرفي لا يعمل على هاتفي منذ التحديث الأخير",
    },
    "english": {
        "eng_01": "My name is {PERSON} and my account number is {ACCOUNT}.",
        "eng_02": "Please send my statement to {EMAIL}.",
        "eng_03": "My card {CARD} was declined at the store, please check.",
        "eng_04": "National ID: {NATIONAL_ID}, mobile: {PHONE}",
        "eng_05": "I transferred {AMOUNT} to IBAN {IBAN} yesterday but the beneficiary has not received it.",
        "eng_06": "Please deliver the new card to {ADDRESS}.",
        "eng_07": "Customer {PERSON} (CIF {CIF}) requested a loan of {AMOUNT}.",
        "eng_08": "What time do the branches close on Fridays?",
        "eng_09": "Tracking number {DECOY14} has not been updated for three days.",
        "eng_10": "Hi, this is {PERSON}. You can reach me at {PHONE} or {EMAIL}.",
        "eng_11": "Card {CARD} was charged {AMOUNT} on {DECOY_DATE}.",
        "eng_12": "The savings certificate pays {DECOY_PCT} per year.",
        "eng_13": "Voucher {DECOY16} expires at the end of the month.",
        "eng_14": "I live at {ADDRESS}. My ID is {NATIONAL_ID}.",
        "eng_15": "Deposit {AMOUNT} into account {ACCOUNT} and confirm by SMS to {PHONE}.",
        "eng_16": "Beneficiary: {PERSON}, {IBAN}",
        "eng_17": "Branch code {DECOY_SHORT} does not show up in the app.",
        "eng_18": "Contact {PERSON} on {PHONE} regarding CIF {CIF}.",
        "eng_19": "How can I open a new savings account?",
        "eng_20": "The mobile app keeps crashing since the last update.",
    },
    "franco_arabic": {
        "fra_01": "ana esmi {PERSON} w ra2am el 7esab {ACCOUNT}",
        "fra_02": "momken tab3atly kashf 7esab 3ala el email {EMAIL}?",
        "fra_03": "el card bta3y ra2am {CARD} etsara2 w 3ayez a2foloh",
        "fra_04": "el ra2am el qawmy {NATIONAL_ID} w el mobile {PHONE}",
        "fra_05": "7awalt {AMOUNT} 3ala el IBAN {IBAN} w ma wasalesh",
        "fra_06": "ana sakn fe {ADDRESS} w 3ayez card gdeed",
        "fra_07": "el 3ameel {PERSON} ra2am el 3ameel {CIF} talab qard bi mablagh {AMOUNT}",
        "fra_08": "el far3 bey2fel emta el nharda?",
        "fra_09": "ra2am el shu7na {DECOY14} et2akharet leh?",
        "fra_10": "kallemny 3ala {PHONE} ana {PERSON}",
        "fra_11": "et5asam {AMOUNT} men el card {CARD} yom {DECOY_DATE}",
        "fra_12": "sama3t en el fayda 3ala el shahada {DECOY_PCT}",
        "fra_13": "ra2am el talab {DECOY16} lessa ta7t el moraga3a",
        "fra_14": "esmi {PERSON} w el ra2am el qawmy {NATIONAL_ID} w el 3enwan {ADDRESS}",
        "fra_15": "e7ot {AMOUNT} fel 7esab {ACCOUNT} w ebe3tly ta2keed 3ala {PHONE}",
        "fra_16": "el IBAN bta3y {IBAN} w esm sa7eb el 7esab {PERSON}",
        "fra_17": "kod el far3 {DECOY_SHORT} mesh beyeftah fel app",
        "fra_18": "ekteb 3ala {EMAIL} aw kallemny 3ala {PHONE} bokhsoos el 3ameel {CIF}",
        "fra_19": "ezzay aftah 7esab tawfeer gdeed?",
        "fra_20": "el app mesh shaghal ma3aya men el update el akheer",
    },
}

SLOT_RE = re.compile(r"\{([A-Z0-9_]+)\}")

# Sampling weights per template kind (no_pii templates are fixed strings, so they
# can only appear once per split because exact duplicates are rejected).
KIND_WEIGHTS = {"pii": 0.70, "decoy": 0.25, "no_pii": 0.05}


# --------------------------------------------------------------------------- #
# Slot value generators
# --------------------------------------------------------------------------- #
@dataclass
class Ctx:
    """Per-example generation context."""
    rng: random.Random
    dialect: str
    arabic_digits: bool  # render digits as Arabic-Indic for this example

    def digits(self, s: str) -> str:
        return to_arabic_indic(s) if self.arabic_digits else s

    def rand_digits(self, n: int) -> str:
        return "".join(self.rng.choice("0123456789") for _ in range(n))


def _group(s: str, size: int, sep: str) -> str:
    return sep.join(s[i:i + size] for i in range(0, len(s), size))


def gen_national_id(ctx: Ctx) -> str:
    century = ctx.rng.choice("23")
    yy = ctx.rng.randint(0 if century == "3" else 50, 6 if century == "3" else 99)
    mm, dd = ctx.rng.randint(1, 12), ctx.rng.randint(1, 28)
    raw = f"{century}{yy:02d}{mm:02d}{dd:02d}" + "00" + ctx.rand_digits(4) + ctx.rand_digits(1)
    assert len(raw) == 14
    if ctx.rng.random() < 0.2:
        raw = " ".join([raw[0], raw[1:7], raw[7:9], raw[9:13], raw[13]])
    return ctx.digits(raw)


def gen_iban(ctx: Ctx) -> str:
    raw = "EG00" + ctx.rand_digits(25)
    return _group(raw, 4, " ") if ctx.rng.random() < 0.35 else raw


def gen_card(ctx: Ctx) -> str:
    body = "0000" + ctx.rand_digits(11)
    raw = body + luhn_check_digit(body)
    assert luhn_valid(raw)
    style = ctx.rng.random()
    if style < 0.4:
        raw = _group(raw, 4, " ")
    elif style < 0.6:
        raw = _group(raw, 4, "-")
    return ctx.digits(raw)


def gen_account(ctx: Ctx) -> str:
    return ctx.digits(str(ctx.rng.randint(1, 9)) + ctx.rand_digits(ctx.rng.randint(11, 15)))


def gen_cif(ctx: Ctx) -> str:
    return ctx.digits(str(ctx.rng.randint(1, 9)) + ctx.rand_digits(ctx.rng.randint(6, 8)))


def gen_phone(ctx: Ctx) -> str:
    op = ctx.rng.choice(["10", "11", "12", "15"])
    sub = "0000" + ctx.rand_digits(4)  # assumed-unissued subscriber block
    style = ctx.rng.random()
    if style < 0.5:
        raw = f"0{op}{sub}"
    elif style < 0.8:
        raw = f"+20{op}{sub}"
    else:
        raw = f"+20 {op} {sub[:4]} {sub[4:]}"
    return ctx.digits(raw)


def gen_person(ctx: Ctx) -> str:
    arabic = ctx.dialect in ("egyptian_arabic", "msa")
    first = ctx.rng.choice(FIRST_AR if arabic else FIRST_EN)
    last = ctx.rng.choice(LAST_AR if arabic else LAST_EN)
    name = f"{first} {last}"
    if ctx.rng.random() < 0.3:
        mid = ctx.rng.choice(FIRST_AR if arabic else FIRST_EN)
        name = f"{first} {mid} {last}"
    if ctx.dialect == "franco_arabic" and ctx.rng.random() < 0.5:
        name = name.lower()
    return name


def gen_address(ctx: Ctx) -> str:
    n = str(ctx.rng.randint(1, 140))
    st, ar, ci = ctx.rng.choice(STREETS), ctx.rng.choice(AREAS), ctx.rng.choice(CITIES)
    if ctx.dialect in ("egyptian_arabic", "msa"):
        return f"{ctx.digits(n)} شارع {st[0]}، {ar[0]}، {ci[0]}"
    if ctx.dialect == "english":
        return f"{n} {st[1]} St, {ar[1]}, {ci[1]}"
    return f"{n} share3 {st[2]}, {ar[2]}, {ci[2]}"


def gen_email(ctx: Ctx) -> str:
    first = ctx.rng.choice(FIRST_EN).lower()
    last = ctx.rng.choice(LAST_EN).lower().replace("-", "")
    sep = ctx.rng.choice([".", "_", ""])
    num = str(ctx.rng.randint(1, 99)) if ctx.rng.random() < 0.5 else ""
    return f"{first}{sep}{last}{num}@{ctx.rng.choice(EMAIL_DOMAINS)}"


def gen_amount(ctx: Ctx) -> str:
    n = ctx.rng.choice([ctx.rng.randint(50, 999), ctx.rng.randint(1000, 99999),
                        ctx.rng.randint(100000, 2500000)])
    num = f"{n:,}" if ctx.rng.random() < 0.5 else str(n)
    if ctx.rng.random() < 0.25:
        num += "." + ctx.rng.choice(["00", "50", "75"])
    num = ctx.digits(num)
    if ctx.dialect in ("egyptian_arabic", "msa"):
        return f"{num} " + ctx.rng.choices(["جنيه", "جنيه مصري", "ج.م"], weights=[6, 3, 1])[0]
    if ctx.dialect == "english":
        return ctx.rng.choice([f"EGP {num}", f"{num} EGP", f"LE {num}", f"{num} Egyptian pounds"])
    return ctx.rng.choice([f"{num} geneh", f"{num} gneh", f"{num} EGP"])


def gen_decoy14(ctx: Ctx) -> str:
    return ctx.digits(ctx.rand_digits(14))


def gen_decoy16(ctx: Ctx) -> str:
    return ctx.digits(ctx.rand_digits(16))


def gen_decoy_date(ctx: Ctx) -> str:
    return ctx.digits(f"{ctx.rng.randint(1, 28):02d}/{ctx.rng.randint(1, 12):02d}/{ctx.rng.randint(2022, 2026)}")


def gen_decoy_short(ctx: Ctx) -> str:
    return ctx.digits(ctx.rand_digits(ctx.rng.randint(3, 4)))


def gen_decoy_pct(ctx: Ctx) -> str:
    return ctx.digits(f"{ctx.rng.randint(5, 27)}%")


SLOT_FUNCS: dict[str, Callable[[Ctx], str]] = {
    "NATIONAL_ID": gen_national_id, "IBAN": gen_iban, "CARD": gen_card, "ACCOUNT": gen_account,
    "CIF": gen_cif, "PHONE": gen_phone, "PERSON": gen_person, "ADDRESS": gen_address,
    "EMAIL": gen_email, "AMOUNT": gen_amount,
    "DECOY14": gen_decoy14, "DECOY16": gen_decoy16, "DECOY_DATE": gen_decoy_date,
    "DECOY_SHORT": gen_decoy_short, "DECOY_PCT": gen_decoy_pct,
}
assert set(ENTITY_LABELS) <= set(SLOT_FUNCS)


# --------------------------------------------------------------------------- #
# Rendering, splitting, leakage checks
# --------------------------------------------------------------------------- #
def render(template: str, ctx: Ctx) -> tuple[str, list[dict]]:
    """Fill a template, recording exact code-point offsets for labelled slots."""
    out: list[str] = []
    entities: list[dict] = []
    pos = cursor = 0
    for m in SLOT_RE.finditer(template):
        literal = template[pos:m.start()]
        out.append(literal)
        cursor += len(literal)
        name = m.group(1)
        value = SLOT_FUNCS[name](ctx)
        if name in ENTITY_LABELS:
            entities.append({"start": cursor, "end": cursor + len(value), "label": name, "text": value})
        out.append(value)
        cursor += len(value)
        pos = m.end()
    out.append(template[pos:])
    return "".join(out), entities


def template_kind(template: str) -> str:
    """'no_pii' (no slots), 'decoy' (only unlabeled slots) or 'pii'."""
    slots = SLOT_RE.findall(template)
    if not slots:
        return "no_pii"
    return "pii" if any(s in ENTITY_LABELS for s in slots) else "decoy"


def _labels_of(template: str) -> set[str]:
    return {s for s in SLOT_RE.findall(template) if s in ENTITY_LABELS}


def assign_templates(seed: int, val_frac: float = 0.15, test_frac: float = 0.15) -> dict[str, dict[str, list[str]]]:
    """Split template IDs into train/validation/test, stratified by dialect and kind.

    Re-shuffles deterministically until validation AND test templates together cover
    every entity label (otherwise per-entity metrics would be undefined).
    """
    for attempt in range(2000):
        rng = random.Random(f"{seed}-template-split-{attempt}")
        result: dict[str, dict[str, list[str]]] = {
            s: {d: [] for d in DIALECTS} for s in ("train", "validation", "test")}
        for dialect in DIALECTS:
            by_kind: dict[str, list[str]] = {}
            for tid, tpl in TEMPLATES[dialect].items():
                by_kind.setdefault(template_kind(tpl), []).append(tid)
            for kind in sorted(by_kind):
                ids = sorted(by_kind[kind])
                rng.shuffle(ids)
                n_val = max(1, round(len(ids) * val_frac))
                n_test = max(1, round(len(ids) * test_frac))
                result["validation"][dialect] += ids[:n_val]
                result["test"][dialect] += ids[n_val:n_val + n_test]
                result["train"][dialect] += ids[n_val + n_test:]
        ok = True
        for split in ("train", "validation", "test"):
            covered: set[str] = set()
            for d in DIALECTS:
                for tid in result[split][d]:
                    covered |= _labels_of(TEMPLATES[d][tid])
            ok = ok and covered == set(ENTITY_LABELS)
        if ok:
            return result
    raise RuntimeError("could not find a template split covering all labels in every split")


def skeleton(example: dict) -> str:
    """Text with entities masked as <LABEL> and digits as 0 (near-duplicate key)."""
    text, ents = example["text"], sorted(example["entities"], key=lambda e: e["start"], reverse=True)
    for e in ents:
        text = text[:e["start"]] + f"<{e['label']}>" + text[e["end"]:]
    text = re.sub(r"[0-9٠-٩]+", "0", text)
    return text


def check_leakage(splits: dict[str, list[dict]]) -> dict[str, object]:
    """Verify split disjointness on template ids, exact text and masked skeletons."""
    report: dict[str, object] = {}
    names = list(splits)
    problems = 0
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            t = {e["template_id"] for e in splits[a]} & {e["template_id"] for e in splits[b]}
            x = {e["text"] for e in splits[a]} & {e["text"] for e in splits[b]}
            s = {skeleton(e) for e in splits[a]} & {skeleton(e) for e in splits[b]}
            report[f"{a}_vs_{b}"] = {"shared_templates": len(t), "shared_exact_texts": len(x), "shared_skeletons": len(s)}
            problems += len(t) + len(x) + len(s)
    report["ok"] = problems == 0
    return report


def generate_split(split: str, n: int, template_ids: dict[str, list[str]], weights: dict[str, float],
                   seed: int, seen: set[str]) -> list[dict]:
    """Generate ``n`` examples for one split, deterministically."""
    rng = random.Random(f"{seed}-{split}")
    total_w = sum(weights.values())
    quotas = {d: int(n * weights[d] / total_w) for d in DIALECTS}
    for d in sorted(DIALECTS, key=lambda k: -weights[k])[: n - sum(quotas.values())]:
        quotas[d] += 1
    examples: list[dict] = []
    for dialect in DIALECTS:
        ids = template_ids[dialect]
        if quotas[dialect] and not ids:
            raise ValueError(f"no templates for {split}/{dialect}")
        made, attempts = 0, 0
        while made < quotas[dialect]:
            attempts += 1
            if attempts > quotas[dialect] * 200 + 1000:
                raise RuntimeError(f"cannot produce {quotas[dialect]} unique examples for {split}/{dialect}")
            if made < len(ids) and attempts <= len(ids):
                tid = ids[made]  # first pass: guarantee every template appears once
            else:
                kind = rng.choices(list(KIND_WEIGHTS), weights=list(KIND_WEIGHTS.values()))[0]
                pool = [t for t in ids if template_kind(TEMPLATES[dialect][t]) == kind] or ids
                tid = rng.choice(pool)
            tpl = TEMPLATES[dialect][tid]
            ctx = Ctx(rng, dialect, arabic_digits=dialect in ("egyptian_arabic", "msa") and rng.random() < 0.3)
            text, ents = render(tpl, ctx)
            if text in seen:
                continue
            seen.add(text)
            ex = {"id": "", "text": text, "entities": ents, "dialect": dialect, "split": split,
                  "template_id": tid, "kind": template_kind(tpl)}
            errs = validate_example(ex)
            if errs:
                raise AssertionError(f"{tid}: {errs} :: {text!r}")
            examples.append(ex)
            made += 1
    rng.shuffle(examples)
    for i, ex in enumerate(examples):
        ex["id"] = f"{split}-{i:05d}"
    return examples


def build_statistics(splits: dict[str, list[dict]], config: dict, leakage: dict) -> dict:
    stats: dict[str, object] = {"generator_version": GENERATOR_VERSION, "config": config,
                                "leakage_check": leakage, "splits": {}}
    for name, exs in splits.items():
        stats["splits"][name] = {
            "n_examples": len(exs),
            "by_dialect": dict(sorted(Counter(e["dialect"] for e in exs).items())),
            "by_kind": dict(sorted(Counter(e["kind"] for e in exs).items())),
            "entities_by_label": dict(sorted(Counter(en["label"] for e in exs for en in e["entities"]).items())),
            "n_entities": sum(len(e["entities"]) for e in exs),
            "n_templates": len({e["template_id"] for e in exs}),
            "frac_without_entities": round(sum(not e["entities"] for e in exs) / max(1, len(exs)), 4),
            "max_text_len_chars": max((len(e["text"]) for e in exs), default=0),
        }
    return stats


def parse_weights(arg: str | None) -> dict[str, float]:
    if not arg:
        return {d: 1.0 for d in DIALECTS}
    weights = {d: 0.0 for d in DIALECTS}
    for part in arg.split(","):
        k, v = part.split("=")
        if k.strip() not in weights:
            raise ValueError(f"unknown dialect '{k}'; choose from {DIALECTS}")
        weights[k.strip()] = float(v)
    return weights


def write_jsonl(path: Path, rows: list[dict]) -> None:
    with path.open("w", encoding="utf-8", newline="\n") as fh:
        for r in rows:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out-dir", type=Path, default=Path(__file__).resolve().parent)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--n-train", type=int, default=600)
    ap.add_argument("--n-val", type=int, default=100)
    ap.add_argument("--n-test", type=int, default=120)
    ap.add_argument("--dialect-weights", type=str, default=None,
                    help="e.g. egyptian_arabic=0.4,msa=0.2,english=0.2,franco_arabic=0.2")
    args = ap.parse_args(argv)

    weights = parse_weights(args.dialect_weights)
    assign = assign_templates(args.seed)
    seen: set[str] = set()
    sizes = {"train": args.n_train, "validation": args.n_val, "test": args.n_test}
    splits = {s: generate_split(s, sizes[s], assign[s], weights, args.seed, seen) for s in sizes}
    leakage = check_leakage(splits)
    if not leakage["ok"]:
        LOG.error("Leakage detected: %s", leakage)
        return 1
    args.out_dir.mkdir(parents=True, exist_ok=True)
    for name, rows in splits.items():
        write_jsonl(args.out_dir / f"{name}.jsonl", rows)
    config = {"seed": args.seed, "sizes": sizes, "dialect_weights": weights}
    config["config_sha256"] = hashlib.sha256(json.dumps(config, sort_keys=True).encode()).hexdigest()[:16]
    stats = build_statistics(splits, config, leakage)
    (args.out_dir / "dataset_statistics.json").write_text(
        json.dumps(stats, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    LOG.info("Wrote %s examples to %s", sum(sizes.values()), args.out_dir)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
