# Annotation guidelines - v0.1-DRAFT (for DPL 3 annotators)

> Draft. Do not start annotating the ~1,500-sentence set until the senior has resolved `taxonomy/open_questions.md` and this file is versioned 1.0.

## 1. Your task
For each sentence, mark every span that is one of the 10 entity types: NATIONAL_ID, IBAN, CARD, ACCOUNT, CIF, PHONE, PERSON, ADDRESS, EMAIL, AMOUNT. Work only from the text of the sentence.

## 2. Golden rules
1. **Mark the value, not the words around it** ("رقم الحساب 123" -> mark `123`).
2. **Include internal spaces/hyphens** of the value; **exclude** punctuation, brackets, quotes and honorifics.
3. **No overlaps.** If two labels fit, use the priority below.
4. **Context decides.** Same digits can be ACCOUNT, CIF, tracking number... read the cue words.
5. **Do not guess.** Unsure -> leave unlabelled and mark `AMBIG` with a short comment.
6. **Both digit scripts** (0-9 and ٠-٩) and all dialects are labelled; Franco-Arabic is normal text.

## 3. Priority when spans compete
IBAN > ACCOUNT (an IBAN contains an account number: mark the whole IBAN). EMAIL > PERSON (names inside an email stay inside EMAIL). ADDRESS > PERSON (person names inside street names stay inside ADDRESS).

## 4. Decision tree for digit strings
```
Is it an email-like string?  -> EMAIL
Starts with EG and ~29 chars? -> IBAN
Mobile pattern (01[0125]... / +20 1[0125]...)?  -> PHONE   (landline: PHONE, pending OQ-04)
14 digits, context = national ID?  -> NATIONAL_ID
13-19 digits, context = card?      -> CARD
Cue "account"/"حساب"?              -> ACCOUNT
Cue "customer no."/"CIF"/"رقم العميل"? -> CIF
Number + currency?                 -> AMOUNT (number AND currency)
Otherwise (tracking, voucher, date, %, branch code, bare number) -> do NOT label
```

## 5. Quick reference (examples are in `examples/examples_catalog.md`)
| Entity | Mark | Do not mark |
|---|---|---|
| NATIONAL_ID | the 14 digits | tracking/order numbers |
| IBAN | whole IBAN, groups included | the 17-digit account part alone, SWIFT |
| CARD | 13-19 digits | voucher numbers, "ending in 1111" |
| ACCOUNT | digits after account cue | phone, reference numbers |
| CIF | digits after customer-number/CIF cue | account/request numbers |
| PHONE | whole number incl. +20 | order numbers, business short codes |
| PERSON | name tokens | honorifics, banks, brands, role words |
| ADDRESS | building + street + area/city | city/area alone, branch names |
| EMAIL | `x@y.z` | @handles, domains |
| AMOUNT | number + currency | %, dates, quantities, bare numbers |

## 6. Special cases
* **Several entities in a row** (`name, IBAN, amount`): label each separately; commas are not part of any span.
* **Typos / invalid checksum:** still label if it clearly is that entity (pending OQ-03).
* **Franco-Arabic names:** `mona fathy`, `A7med` are PERSON.
* **Truncated/masked numbers:** if unsure, `AMBIG` (OQ-06).
* **Foreign names/addresses** in English text are labelled the same way.

## 7. Workflow and quality
1. Annotator A and B work independently (no discussion). 2. Disagreements go to an adjudicator, who decides and writes the rule that was missing. 3. Every new rule is added to this file (bump the version). 4. Agreement is measured per entity and dialect (pairwise span-F1 and token-level Cohen's kappa - metric choice pending, see DPL 3). 5. Pilot first: annotate 50 sentences, review, fix the guidelines, then start.

## 8. Version history
| Version | Date | Change |
|---|---|---|
| 0.1-DRAFT | (fill in) | initial draft, unreviewed |
