#!/usr/bin/env python3
"""Build examples/examples.jsonl + examples/examples_catalog.md from hand-written markup.

Markup: ``[[LABEL:value]]`` marks an entity. Offsets are COMPUTED from the markup (never typed by
hand), so the 0-based / end-exclusive / code-point convention is guaranteed by construction.
All values are FICTIONAL (see docs/data_security.md): national IDs use governorate 00, IBANs use bank/branch 0000,
cards use BIN 0000, phones/accounts are random-looking, emails use example.* domains.

Categories: positive | hard_negative (a look-alike that must NOT get ``focus`` label) | edge.
Flags: checksum_invalid, landline, proposal=<OQ id> (labelling follows a PROPOSED, unconfirmed policy).
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from shared.data_utils.spans import to_arabic_indic, validate_example  # noqa: E402
from shared.data_utils.validators import iban_check_digits, make_iban  # noqa: E402
from shared.data_utils.checksums import luhn_check_digit  # noqa: E402

OUT = ROOT / "dpl_02_pii_taxonomy" / "examples"


def _card(body: str) -> str:
    return body + luhn_check_digit(body)


def _group4(s: str, sep: str = " ") -> str:
    return sep.join(s[i:i + 4] for i in range(0, len(s), 4))


CARD_A, CARD_B, CARD_C = _card("000012345678901"), _card("000098765432109"), _card("000055550000111")
CARD_BAD = CARD_A[:-1] + str((int(CARD_A[-1]) + 1) % 10)
IBAN_A = make_iban("0000", "0000", "00000000000000001")
IBAN_B = make_iban("0000", "0000", "00000000000000042")
IBAN_C = make_iban("0000", "0000", "00000000000000777")
IBAN_BAD = IBAN_A[:-1] + str((int(IBAN_A[-1]) + 1) % 10)
NID_A, NID_B, NID_C = "29001010012345", "30205150000216", "28812310056782"
C = dict(
    NID_A=NID_A, NID_B=NID_B, NID_C=NID_C, NID_A_AR=to_arabic_indic(NID_A), NID_A_SP="2 900101 00 1234 5",
    CARD_A=CARD_A, CARD_A_SP=_group4(CARD_A), CARD_B_HY=_group4(CARD_B, "-"), CARD_C_AR=to_arabic_indic(CARD_C),
    CARD_B_SP=_group4(CARD_B), CARD_BAD=CARD_BAD,
    IBAN_A=IBAN_A, IBAN_B_SP=_group4(IBAN_B), IBAN_C_LOW=IBAN_C.lower(), IBAN_B=IBAN_B, IBAN_C=IBAN_C, IBAN_BAD=IBAN_BAD,
    IBAN_A_SP=_group4(IBAN_A),
    P_LOCAL="01000001234", P_INTL="+201100005678", P_SP="+20 12 0000 9012", P_AR=to_arabic_indic("01000001234"),
    P_015="015 0000 3456", P_LAND="02 2345 6789",
)

# (focus, category, dialect, markup, note, flags)
EX: list[tuple] = [
 # ---------------- NATIONAL_ID ----------------
 ("NATIONAL_ID", "positive", "egyptian_arabic", "رقمي القومي [[NATIONAL_ID:{NID_A}]] عايز اغير بياناتي", "plain 14 digits", {}),
 ("NATIONAL_ID", "positive", "msa", "الرقم القومي للعميل: [[NATIONAL_ID:{NID_B}]]", "label + colon cue", {}),
 ("NATIONAL_ID", "positive", "english", "My national ID is [[NATIONAL_ID:{NID_C}]].", "trailing period excluded from span", {}),
 ("NATIONAL_ID", "positive", "franco_arabic", "el ra2am el qawmy [[NATIONAL_ID:{NID_A_SP}]]", "grouped with spaces: separators inside the span", {}),
 ("NATIONAL_ID", "positive", "egyptian_arabic", "الرقم القومي [[NATIONAL_ID:{NID_A_AR}]]", "Arabic-Indic digits", {}),
 ("NATIONAL_ID", "hard_negative", "english", "Tracking number 12345678901234 was delivered yesterday.", "14 digits but a tracking number (century digit 1 is invalid too)", {}),
 ("NATIONAL_ID", "hard_negative", "egyptian_arabic", "رقم الشحنة 29912310012345 وصلت النهارده", "structure looks like a national ID but context says shipment number", {}),
 ("NATIONAL_ID", "hard_negative", "msa", "رقم المرجع 5512340098761 قيد المعالجة", "13 digits, reference number", {}),
 # ---------------- CARD ----------------
 ("CARD", "positive", "egyptian_arabic", "الكارت بتاعي رقم [[CARD:{CARD_A}]] اتسرق", "plain 16 digits, Luhn-valid", {}),
 ("CARD", "positive", "msa", "بطاقتي رقم [[CARD:{CARD_A_SP}]] قد فُقدت", "space-grouped 4-4-4-4", {}),
 ("CARD", "positive", "english", "Card [[CARD:{CARD_B_HY}]] was declined.", "hyphen-grouped", {}),
 ("CARD", "positive", "egyptian_arabic", "رقم الكارت [[CARD:{CARD_C_AR}]]", "Arabic-Indic digits", {}),
 ("CARD", "positive", "franco_arabic", "el card ra2am [[CARD:{CARD_B_SP}]] etsara2", "franco + grouped", {}),
 ("CARD", "hard_negative", "english", "Voucher 4455667788990011 expires at the end of the month.", "16 digits, voucher cue (and fails Luhn)", {}),
 ("CARD", "hard_negative", "msa", "رقم الطلب 1234567890123456 قيد المراجعة", "16-digit order number", {}),
 ("CARD", "hard_negative", "english", "My card ending in 1111 was charged.", "last-4 reference only (PROPOSED: not labelled, OQ-06)", {"proposal": "OQ-06"}),
 ("CARD", "edge", "english", "My card [[CARD:{CARD_BAD}]] keeps failing.", "fails Luhn but context says card (PROPOSED: label by context, OQ-03)", {"checksum_invalid": True, "proposal": "OQ-03"}),
 # ---------------- IBAN ----------------
 ("IBAN", "positive", "egyptian_arabic", "حولت على الايبان [[IBAN:{IBAN_A}]] وماوصلتش", "compact 29 chars", {}),
 ("IBAN", "positive", "msa", "الحساب المصرفي الدولي [[IBAN:{IBAN_B_SP}]]", "grouped by 4", {}),
 ("IBAN", "positive", "english", "Beneficiary IBAN: [[IBAN:{IBAN_A_SP}]]", "grouped by 4", {}),
 ("IBAN", "positive", "franco_arabic", "el IBAN bta3y [[IBAN:{IBAN_C_LOW}]]", "lower-case country code", {}),
 ("IBAN", "positive", "english", "Please send to [[IBAN:{IBAN_C}]], thanks.", "comma after span excluded", {}),
 ("IBAN", "hard_negative", "english", "Account number 00000000000000001 is active.", "17-digit account part without EG prefix: ACCOUNT context, not IBAN", {}),
 ("IBAN", "hard_negative", "english", "See file EG-2024-report for details.", "starts with EG but is not an IBAN", {}),
 ("IBAN", "hard_negative", "english", "The SWIFT code ABCDEGCX identifies the bank.", "SWIFT/BIC-like code (business identifier)", {}),
 ("IBAN", "edge", "english", "Transfer to [[IBAN:{IBAN_BAD}]] please.", "bad mod-97 checksum, still IBAN-shaped (PROPOSED: label, OQ-03)", {"checksum_invalid": True, "proposal": "OQ-03"}),
 # ---------------- ACCOUNT ----------------
 ("ACCOUNT", "positive", "egyptian_arabic", "رقم حسابي [[ACCOUNT:123456789012]] عايز كشف حساب", "cue: رقم حسابي", {}),
 ("ACCOUNT", "positive", "msa", "أرغب في الاستعلام عن رصيد الحساب رقم [[ACCOUNT:5678901234567]]", "cue: الحساب رقم", {}),
 ("ACCOUNT", "positive", "english", "Deposit into account [[ACCOUNT:9988776655443]] today.", "cue: account", {}),
 ("ACCOUNT", "positive", "franco_arabic", "ra2am el 7esab [[ACCOUNT:456789012345]] mesh beyeftah", "cue: ra2am el 7esab", {}),
 ("ACCOUNT", "positive", "english", "Account No. [[ACCOUNT:112233445566]], branch Dokki.", "abbreviation cue", {}),
 ("ACCOUNT", "hard_negative", "english", "Call me on 01000001234 about the account.", "digits are a phone number (not ACCOUNT)", {}),
 ("ACCOUNT", "hard_negative", "msa", "رقم المرجع 556677889900 الخاص بالطلب", "reference number, no account cue", {}),
 ("ACCOUNT", "hard_negative", "egyptian_arabic", "الفايدة 15% على الحساب الجاري", "percentage near the word account", {}),
 # ---------------- CIF ----------------
 ("CIF", "positive", "egyptian_arabic", "رقم العميل [[CIF:4567890]] طلب قرض", "cue: رقم العميل", {}),
 ("CIF", "positive", "msa", "رقم العميل (CIF): [[CIF:12345678]]", "cue incl. latin acronym", {}),
 ("CIF", "positive", "english", "Customer CIF [[CIF:7654321]] requested a loan.", "cue: CIF", {}),
 ("CIF", "positive", "franco_arabic", "ra2am el 3ameel [[CIF:3456789]] talab qard", "franco cue", {}),
 ("CIF", "positive", "english", "CIF number: [[CIF:23456789]].", "cue + colon", {}),
 ("CIF", "hard_negative", "english", "Account 123456789012 belongs to the customer.", "ACCOUNT cue, not CIF", {}),
 ("CIF", "hard_negative", "egyptian_arabic", "رقم الطلب 4567890 لسه تحت المراجعة", "7-digit request number", {}),
 ("CIF", "hard_negative", "msa", "رمز الفرع 4521 غير متاح", "branch code", {}),
 # ---------------- PHONE ----------------
 ("PHONE", "positive", "egyptian_arabic", "موبايلي [[PHONE:{P_LOCAL}]] كلمني", "local 11 digits", {}),
 ("PHONE", "positive", "msa", "الهاتف المحمول [[PHONE:{P_INTL}]]", "+20 compact", {}),
 ("PHONE", "positive", "english", "Reach me at [[PHONE:{P_SP}]] or by email.", "+20 spaced", {}),
 ("PHONE", "positive", "egyptian_arabic", "رقمي [[PHONE:{P_AR}]]", "Arabic-Indic digits", {}),
 ("PHONE", "positive", "franco_arabic", "kallemny 3ala [[PHONE:{P_015}]]", "015 prefix, spaced", {}),
 ("PHONE", "hard_negative", "egyptian_arabic", "رقم الطلب 03456789012 لسه بيتراجع", "11 digits but prefix 034 is not a mobile prefix", {}),
 ("PHONE", "hard_negative", "english", "Our hotline short code 16999 is available 24/7.", "business short code (PROPOSED: not personal PII, OQ-04)", {"proposal": "OQ-04"}),
 ("PHONE", "hard_negative", "msa", "تم تحويل 01000001234567 جنيه", "too many digits, not a phone", {}),
 ("PHONE", "edge", "english", "Landline: [[PHONE:{P_LAND}]]", "landline format (PROPOSED: label as PHONE, OQ-04)", {"landline": True, "proposal": "OQ-04"}),
 # ---------------- PERSON ----------------
 ("PERSON", "positive", "egyptian_arabic", "اسمي [[PERSON:أحمد حسن]] وعايز اسأل", "two-token name", {}),
 ("PERSON", "positive", "msa", "قام السيد [[PERSON:محمد إبراهيم السيد]] بالإيداع", "honorific السيد excluded (PROPOSED, OQ-07)", {"proposal": "OQ-07"}),
 ("PERSON", "positive", "english", "Customer: Mr. [[PERSON:Karim El-Sayed]]", "'Mr.' excluded (PROPOSED, OQ-07)", {"proposal": "OQ-07"}),
 ("PERSON", "positive", "franco_arabic", "ana [[PERSON:mona fathy]] w 3ayza a3mel card", "lower-case franco name", {}),
 ("PERSON", "positive", "english", "[[PERSON:Sara]] called the branch.", "first name only (PROPOSED: label, OQ-07)", {"proposal": "OQ-07"}),
 ("PERSON", "hard_negative", "msa", "أودعت المبلغ في البنك الأهلي أمس", "bank name is an organisation", {}),
 ("PERSON", "hard_negative", "english", "The customer asked about the savings certificate.", "role word 'customer'", {}),
 ("PERSON", "hard_negative", "egyptian_arabic", "فاتورة فودافون جت غلط", "brand name", {}),
 ("PERSON", "edge", "english", "Send it to [[EMAIL:ahmed.hassan@example.com]] today.", "name inside an email is NOT a separate PERSON", {}),
 # ---------------- ADDRESS ----------------
 ("ADDRESS", "positive", "egyptian_arabic", "انا ساكن في [[ADDRESS:12 شارع التحرير، الدقي، الجيزة]] وعايز كارت", "street + area + city", {}),
 ("ADDRESS", "positive", "msa", "العنوان: [[ADDRESS:٤٥ شارع فيصل، الهرم، الجيزة]]", "Arabic-Indic building number", {}),
 ("ADDRESS", "positive", "english", "Deliver to [[ADDRESS:7 Gameat El Dowal St, Mohandessin, Giza]].", "street + area + city; period excluded", {}),
 ("ADDRESS", "positive", "franco_arabic", "ana sakn fe [[ADDRESS:21 share3 el geish, shobra, el qahera]]", "franco address", {}),
 ("ADDRESS", "positive", "english", "I live at [[ADDRESS:Building 5, Street 9, Maadi]].", "building + street + area", {}),
 ("ADDRESS", "hard_negative", "english", "The Cairo branch closes at 3 pm.", "city used as branch name (PROPOSED: not an address, OQ-08)", {"proposal": "OQ-08"}),
 ("ADDRESS", "hard_negative", "egyptian_arabic", "فرع المعادي بيقفل امتى؟", "branch location, not a customer address", {}),
 ("ADDRESS", "hard_negative", "msa", "تقع الوزارة في وسط المدينة", "generic place description", {}),
 ("ADDRESS", "edge", "egyptian_arabic", "ابعتلي على [[ADDRESS:شارع مصطفى النحاس، مدينة نصر]]", "street name contains a person name: whole span is ADDRESS only", {}),
 # ---------------- EMAIL ----------------
 ("EMAIL", "positive", "egyptian_arabic", "ابعتلي على [[EMAIL:ahmed.hassan42@example.com]] كشف الحساب", "standard", {}),
 ("EMAIL", "positive", "msa", "البريد الإلكتروني: [[EMAIL:mona_fathy@example.org]]", "after colon", {}),
 ("EMAIL", "positive", "english", "Email me at [[EMAIL:karim.saad7@example.net]].", "trailing period excluded", {}),
 ("EMAIL", "positive", "franco_arabic", "ekteb 3ala [[EMAIL:sara.morsy@example.com]] aw kallemny", "franco", {}),
 ("EMAIL", "positive", "english", "Contact ([[EMAIL:omar.gamal@example.org]]) for details.", "parentheses excluded", {}),
 ("EMAIL", "hard_negative", "english", "Follow us at @examplebank on social media.", "social handle", {}),
 ("EMAIL", "hard_negative", "english", "Visit example.com for more information.", "domain/website only", {}),
 ("EMAIL", "hard_negative", "msa", "المراسلات على عنوان البريد الرسمي للفرع", "mentions email without an address", {}),
 # ---------------- AMOUNT ----------------
 ("AMOUNT", "positive", "egyptian_arabic", "حولت [[AMOUNT:5000 جنيه]] وماوصلتش", "number + currency word", {}),
 ("AMOUNT", "positive", "msa", "قرض شخصي بقيمة [[AMOUNT:12,500 جنيه مصري]]", "thousands separator + currency", {}),
 ("AMOUNT", "positive", "english", "Charged [[AMOUNT:EGP 1,250.50]] on your card.", "currency before number, decimals", {}),
 ("AMOUNT", "positive", "franco_arabic", "e7ot [[AMOUNT:2000 geneh]] fel 7esab", "franco currency", {}),
 ("AMOUNT", "positive", "egyptian_arabic", "السحب الاقصى [[AMOUNT:٣٠٠٠ جنيه]] في اليوم", "Arabic-Indic digits", {}),
 ("AMOUNT", "hard_negative", "english", "The savings certificate pays 15% per year.", "percentage is not an amount", {}),
 ("AMOUNT", "hard_negative", "msa", "تاريخ العملية 12/03/2025", "date", {}),
 ("AMOUNT", "hard_negative", "egyptian_arabic", "عايز 3 كروت جداد", "quantity without currency", {}),
 ("AMOUNT", "edge", "english", "I sent 5000 yesterday.", "bare number, money verb, no currency (PROPOSED: not labelled, OQ-09)", {"proposal": "OQ-09"}),
 # ---------------- multi-entity / adjacency edge cases ----------------
 ("PERSON", "edge", "egyptian_arabic", "اسمي [[PERSON:أحمد حسن]] والرقم القومي [[NATIONAL_ID:{NID_A}]] وموبايلي [[PHONE:{P_LOCAL}]]", "three entities, adjacent separators", {}),
 ("IBAN", "edge", "english", "Beneficiary: [[PERSON:Mona Fathy]], [[IBAN:{IBAN_A}]], amount [[AMOUNT:EGP 3,000]]", "comma-separated list of entities", {}),
 ("CARD", "edge", "msa", "الحساب [[ACCOUNT:123456789012]] والبطاقة [[CARD:{CARD_A}]]", "ACCOUNT and CARD in one sentence", {}),
]

MARK = re.compile(r"\[\[([A-Z_]+):(.*?)\]\]")


def parse(markup: str) -> tuple[str, list[dict]]:
    """Turn markup into (plain text, entities) with computed offsets."""
    out, ents, pos, cursor = [], [], 0, 0
    for m in MARK.finditer(markup):
        lit = markup[pos:m.start()]
        out.append(lit); cursor += len(lit)
        out.append(m.group(2))
        ents.append({"start": cursor, "end": cursor + len(m.group(2)), "label": m.group(1), "text": m.group(2)})
        cursor += len(m.group(2)); pos = m.end()
    out.append(markup[pos:])
    return "".join(out), ents


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    for i, (focus, cat, dialect, markup, note, flags) in enumerate(EX, 1):
        text, ents = parse(markup.format(**C))
        row = {"id": f"ex-{i:03d}", "focus": focus, "category": cat, "dialect": dialect, "text": text,
               "entities": ents, "note": note, "flags": flags}
        errs = validate_example(row)
        if errs:
            raise AssertionError(f"{row['id']}: {errs}")
        rows.append(row)
    with (OUT / "examples.jsonl").open("w", encoding="utf-8", newline="\n") as fh:
        for r in rows:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")
    lines = ["# Examples catalog (auto-generated by `scripts/build_examples.py` - do not edit)", "",
             "All values are fictional. `PROPOSED` = labelling follows a proposed, not yet confirmed policy (see `taxonomy/open_questions.md`).", ""]
    for label in dict.fromkeys(r["focus"] for r in rows):
        lines += [f"## {label}", "", "| Category | Dialect | Text | Labelled spans | Note |", "|---|---|---|---|---|"]
        for r in (x for x in rows if x["focus"] == label):
            spans = "; ".join(f"`{e['label']}`:`{e['text']}`" for e in r["entities"]) or "(none)"
            flag = " **PROPOSED " + r["flags"]["proposal"] + "**" if "proposal" in r["flags"] else ""
            lines.append(f"| {r['category']} | {r['dialect']} | {r['text']} | {spans} | {r['note']}{flag} |")
        lines.append("")
    (OUT / "examples_catalog.md").write_text("\n".join(lines), encoding="utf-8")
    print(f"wrote {len(rows)} examples")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
