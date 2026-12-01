# Egyptian Banking PII Taxonomy - v0.1-DRAFT

> **Status:** draft for senior review. Verified rules are marked **[verified]**; my suggested policies are **[PROPOSAL]**; things I could not confirm are **[unverified]**.
> The machine-readable twin is `entities.yaml`. Open decisions: `open_questions.md`. Examples (89, validated by script): `../examples/examples_catalog.md`.
> Offsets: 0-based, end-exclusive, Unicode code points (`docs/data_conventions.md`).

## Cross-cutting rules (all entities)
1. **One flat layer.** No nested/overlapping spans. IBAN contains an account number but is labelled IBAN only. A name inside an email or address is not a separate PERSON. **[PROPOSAL]**
2. **Span = the value only.** Exclude cue words ("رقم الحساب", "IBAN:"), titles, quotes, brackets, and trailing punctuation. Spaces/hyphens *inside* a number or IBAN stay in the span.
3. **Digits.** ASCII and Arabic-Indic digits are both labelled as written (`٠١٢٣` = `0123`).
4. **Label by format + context.** A value that looks like an entity and is used as that entity is labelled even if its checksum fails (typos are still sensitive). A look-alike used as something else (tracking number, voucher) is not labelled. **[PROPOSAL, OQ-03]**
5. **Dialects.** Arabic script, Latin script and Franco-Arabic (7=ح, 3=ع, 2=ء/ق, 5=خ, 9=ص/ق) are all labelled. Mixed-language sentences are annotated normally.
6. **When really ambiguous** (bare number, no cue): do not label; mark the sentence `AMBIG` for adjudication.

## Entity cards

### NATIONAL_ID - الرقم القومي
* **Definition:** 14-digit Egyptian national number of a person.
* **Structure [verified]:** `C YYMMDD GG SSSS K` - century digit (2 = 1900-1999, 3 = 2000-2099), birth date, 2-digit governorate code, 4-digit serial (13th digit odd = male, even = female), final digit.
* **Validation:** 14 digits; century 2 or 3; valid calendar date. Governorate 01-88 **[unverified]**. Final digit **not checked** (sources conflict, OQ-02).
* **Span:** all 14 digits incl. internal spaces. **Cues:** الرقم القومي / national ID / ra2am qawmy.
* **Not this:** shipment/tracking/order numbers (even 14 digits), 13/15-digit numbers, passports.
* **Edge:** grouped `2 900101 00 1234 5`; Arabic-Indic digits; several IDs in one sentence.

### IBAN
* **Structure [verified]:** `EG` + 2 check digits + 4 bank + 4 branch + 17 account = **29 characters**; checksum ISO 13616 mod-97.
* **Span:** whole IBAN incl. groups of 4 and any letter case. **Not this:** bare 17-digit account number, SWIFT/BIC codes, other "EG..." tokens.
* **Edge:** invalid checksum but IBAN-shaped -> label **[PROPOSAL OQ-03]**.

### CARD
* **Structure [unverified for Egypt]:** 13-19 digits (usually 16), optional space/hyphen grouping; Luhn.
* **Span:** all digits incl. separators. **Not this:** voucher/order numbers, last-4-only references **[PROPOSAL OQ-06]**, CVV/PIN/expiry (credentials, OQ-10).

### ACCOUNT - رقم الحساب
* **No universal format found [unverified].** Annotate by cue words; the digits alone are not decisive. **Span:** digits only. **Not this:** phone numbers, reference numbers, IBAN, CIF.

### CIF - رقم العميل
* **Definition:** internal customer identifier of the bank; format is bank-specific **[unverified]**. Cue-based. **Span:** digits only. **Not this:** ACCOUNT numbers, request/order numbers, branch codes.
* **Confusion to watch:** ACCOUNT vs CIF vs NATIONAL_ID digit strings - rely on the cue word.

### PHONE
* **Mobile [verified]:** prefix 10/11/12/15 + 8 digits; written `01x xxxxxxxx`, `+20 1x xxxxxxxx`, `0020...`. The prefix does not reliably identify the operator (number portability).
* **Span:** from `+` or first digit to last digit incl. internal spaces/hyphens. **Landlines:** label **[PROPOSAL OQ-04]**. **Not this:** non-mobile 11-digit order numbers, business short codes **[PROPOSAL]**.

### PERSON
* **Definition:** name of a natural person. Full, partial or first-name-only **[PROPOSAL OQ-07]**; Arabic, Latin and Franco spellings; lower-case allowed.
* **Span:** name tokens only; **exclude** honorifics (السيد، السيدة، د.، Mr., Mrs., Eng.) **[PROPOSAL]**. **Not this:** banks, companies, brands, role words, name parts inside EMAIL/ADDRESS.

### ADDRESS
* **Definition:** street-level address of a person. **Span:** first address token (building number/"Building 5"/شارع) through last token (area/city), commas included. **Not this:** a city/area alone such as a branch name **[PROPOSAL OQ-08]**; generic places. Street names containing person names stay inside the ADDRESS span.

### EMAIL
* **Span:** `local@domain`, excluding surrounding punctuation/brackets. **Not this:** @handles, bare domains/URLs, the word "email" without an address.

### AMOUNT
* **Definition:** monetary amount **with explicit currency** (جنيه / جنيه مصري / ج.م / EGP / LE / geneh). **Span:** number + currency together incl. separators and decimals. **Not this:** percentages, dates, quantities, bare numbers **[PROPOSAL OQ-09]**.
* **Caveat:** whether AMOUNT is PII at all is undecided (OQ-01).

## Out of scope in v0.1 (not labelled)
Passwords, PIN, OTP, CVV, card expiry, passport numbers, standalone dates (including dates of birth), URLs, religion/health data. Credential handling is DPL 5's secret-stripping job; whether a label is needed is OQ-10.

## Sources used while drafting
* National number structure: https://en.wikipedia.org/wiki/Egyptian_National_Identity_Card (check-digit status: "optional"); third-party libraries disagree on the check algorithm (e.g. https://docs.rs/crate/idsmith/0.5.4/source/src/personal_id/eg.rs applies Luhn on 13 digits; https://www.nuget.org/packages/Egypt.Net.Core/ lists governorate range 01-88).
* Egypt IBAN (29 chars, EG + check + 4 + 4 + 17): https://wise.com/gi/iban/egypt and https://qonto.com/en/iban/egypt (the Wise sample IBAN also passes our mod-97 implementation, an independent check of the code).
* Mobile prefixes 10/11/12/15, 11 digits domestic: https://en.wikipedia.org/wiki/Telephone_numbers_in_Egypt , https://www.mycountrymobile.com/country-code/egypt/ (portability note).
* **Not consulted:** official Civil Status / Central Bank of Egypt / NTRA specifications, bank-internal formats. Ask the senior whether authoritative documents exist.
