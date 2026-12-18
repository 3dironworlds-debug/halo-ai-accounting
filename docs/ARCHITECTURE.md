# Architecture

The desktop application uses PySide6 views, Python accounting services and SQLite. The architecture is local-first and shares a single data model across both languages.

```mermaid
flowchart TD
  A[PySide6 Persian / English UI] --> B[Accounting services]
  A --> C[Presentation localization]
  C --> D[English JSON catalog / original Persian]
  B --> E[(SQLite)]
  B --> F[Journal and audit log]
  A --> G[Reports and HTML prints]
  G --> E
  A --> H[Optional local AI review]
  H --> I[Configured OpenAI-compatible endpoint]
```

- `run_app.py`: startup and clean language-change relaunch.
- `app/i18n.py`, `app/translations/en.json`: shared localization boundary and persistent preference.
- `app/ui/`: main window, dialogs and feature-specific Qt pages.
- `app/accounting/`: journals, invoicing, sales/POS, returns, stock, checks, financial reports.
- `app/core/`: role permissions, password hashing, audit trail, numbering, backup, print and license prototype.
- `app/db.py`: SQLite schema, migrations and demo seed.
- `app/ai/`: optional internal-control review client and prompts.
- `app/db_adapters/`: future MySQL scaffold (not a supported runtime backend).
- `tests/`: original and added tests. Runtime data are isolated from user data.

Journal audit rows now use the journal's existing transaction, including when a purchase/sale or other accounting workflow supplies a connection. This avoids a second SQLite writer while the first transaction holds the lock. Remaining workflows require wider atomicity and concurrency review.
