# Data security policy (draft - confirm with Pianat.ai security owner)

1. **Never commit:** credentials, API keys, tokens, real customer PII, private/licensed datasets (Bayanat/SITR until cleared), model checkpoints and adapters. `.gitignore` enforces the common cases; reviewers must still check diffs.
2. **Secrets** live in `.env` (git-ignored); `.env.example` has empty placeholders only.
3. **Synthetic data safety (DPL 1 choices):** National IDs use governorate code `00` (unassigned); IBANs use check digits `00` (never valid; valid range 02-98); cards use BIN prefix `0000` (not an issuer range) with a valid Luhn digit; emails use reserved `example.*` domains; phone subscriber blocks start `0000` (**assumed** unissued - not verified); names/addresses are random combinations of common names and generic places. Residual risk: random combinations can coincide with real people/places.
4. **Sending text to external APIs (DPL 4):** synthetic data only until security approves otherwise.
5. **Logging:** never log raw PII from real data; log counts and hashes.
6. **Real data (future):** stored outside the repo, access-controlled, paths via environment variables.
