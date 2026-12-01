# Open questions for the senior / Pianat.ai (DPL 2)

The brief lists the entities but not the policy for the cases below. Each has my **PROPOSAL** (marked in the examples and guidelines)
and the trade-off. **None of these is a decision until the senior confirms it** - record the answer in `docs/decisions/` (new ADR) and update
`entities.yaml`, `guidelines.md` and `examples/`.

| ID | Question | Proposal (mine, unconfirmed) | Trade-off |
|---|---|---|---|
| OQ-01 | Is AMOUNT PII, or "sensitive financial data"? Does it belong in the PII benchmark at all? | Keep it as an entity (the brief lists it); report AMOUNT metrics separately so it can be dropped from headline PII scores | Amounts are rarely identifying alone; including them can inflate scores and add noise |
| OQ-02 | National-ID last digit: official check algorithm? | Do **not** check it. Validate structure only (14 digits, century 2/3, real birth date) | Sources conflict (Wikipedia: optional check digit; some libraries apply Luhn on 13 digits; one library claims a private algorithm). A wrong rule would reject real IDs |
| OQ-03 | If a checksum fails (IBAN mod-97, card Luhn), is it still labelled? | Yes if format + context say it is that entity (typos of real data are still sensitive); checksum is a validation aid for regex baselines | Labelling invalid values favours recall/privacy; hurts precision of checksum-based baselines (DPL 4) |
| OQ-04 | PHONE scope: landlines? business hotlines/short codes? | Landlines = PHONE; business short codes (e.g. 5-digit hotlines) = not labelled | Landlines can identify a person; hotlines are public business info |
| OQ-05 | ACCOUNT and CIF formats per bank | No digit-length rule; label by cue words; ambiguous bare numbers are left unlabelled and flagged for adjudication | Higher precision, lower recall on cue-less text. Needs real bank format samples from Pianat.ai |
| OQ-06 | Masked / partial card numbers (`**** 1111`, "ending in 1111") | Last-4-only references are NOT labelled; fully visible numbers are CARD. Partially masked with many digits visible: undecided | Last-4 alone is not identifying; but first-6 + last-4 can be |
| OQ-07 | PERSON: honorifics, first-name-only, nicknames | Exclude honorifics; label first-name-only mentions; label Franco/Latin spellings | First-name-only mentions inflate PERSON counts and are noisy |
| OQ-08 | ADDRESS granularity | Label street/building-level spans; city or area alone (branch names) is not an address | Lower recall for coarse locations |
| OQ-09 | AMOUNT without a currency ("sent 5000") | Not labelled; currency (word or symbol) required | Misses implicit amounts |
| OQ-10 | Credentials (OTP, PIN, CVV, passwords) | Outside the 10 labels; DPL 5 strips them with a scanner. Decide whether they need a label (e.g. SECRET) for detection | Adding a label changes every later DPL |
| OQ-11 | Annotation unit and mixed-dialect sentences | Sentence-level; dialect = dominant language, mixed sentences get the dominant one | Needs a rule for Arabic-English code-switching |
| OQ-12 | Real sample text from Pianat.ai available to calibrate? | Ask. Until then all examples are synthetic | Synthetic examples reflect my assumptions, not real customer wording |

## How to use this list
1. Bring this table to the senior review (30 minutes).
2. For each row write: decision, who decided, date. 3. Update the files above, bump the version to 1.0, tag the commit.
