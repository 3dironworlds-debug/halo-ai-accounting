# Changelog

## v0.1.1 — Localization maintenance candidate

- Localize selected built-in account and demo labels at display time, dashboard types and status bar.
- Pin PySide6 6.8.3 (Windows validation: 46 tests passed before this follow-up).
- Use native Windows screenshot rendering; add two label-preservation regression cases.

- Default to English for fresh installations; retain saved Persian preference.
- Localize six business-code selectors and associated account, party, product, check, cash/bank and role displays without changing stored codes.
- Add three regression cases. Local results: 21 passed; 23 blocked by missing PySide6. GUI validation remains required.

## v0.1.0 — Bilingual development preview

- Preserve the original Halo AI Accounting architecture and Persian workflow; add English UI catalog and persistent language selection with RTL/LTR restart.
- Localize print templates, diagnostic presentation, report labels and AI review prompts.
- Keep record identifiers, amounts, saved business text and schema stable; do not ship original local data.
- Use the existing transaction for journal audit writes to avoid SQLite writer locking in nested accounting operations.
- Add isolated bilingual and transaction regression tests, installation instructions, source attribution, identity artwork and CI configuration.
- Verification: 12 original tests and 6 new tests passed locally; 23 original Qt-dependent tests blocked by unavailable PySide6. Actual GUI and local AI server behavior still require testing.


### Authentication and compatibility improvements

- Mandatory password change for flagged accounts before GUI access.
- Bilingual password-change prompts and validation.
- Minimum 12-character password during mandatory reset.
- Deprecated UTC API replaced without changing stored date format.
- 48 automated tests passed on Windows.
- Mandatory password-change workflow manually verified.

### Known limitations

- License activation remains a prototype, not secure commercial licensing.
- Default bootstrap credentials remain present.
- Full session-security and localization coverage are not yet certified.
