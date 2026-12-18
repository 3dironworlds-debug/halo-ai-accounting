# Changelog

## v0.1.0 — Bilingual development preview

- Preserve the original Halo AI Accounting architecture and Persian workflow; add English UI catalog and persistent language selection with RTL/LTR restart.
- Localize print templates, diagnostic presentation, report labels and AI review prompts.
- Keep record identifiers, amounts, saved business text and schema stable; do not ship original local data.
- Use the existing transaction for journal audit writes to avoid SQLite writer locking in nested accounting operations.
- Add isolated bilingual and transaction regression tests, installation instructions, source attribution, identity artwork and CI configuration.
- Verification: 12 original tests and 6 new tests passed locally; 23 original Qt-dependent tests blocked by unavailable PySide6. Actual GUI and local AI server behavior still require testing.
