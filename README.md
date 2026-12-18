# Halo AI Accounting

![Halo AI Accounting — project artwork](assets/social-preview.png)

**A bilingual Persian/English, local-first desktop accounting and point-of-sale application, engineered by Iron Crow and implemented with GPT-assisted coding.**

[فارسی](README.fa.md) · [Architecture](docs/ARCHITECTURE.md) · [Security](SECURITY.md) · [Release notes](CHANGELOG.md)

> Development preview. Intended for evaluation with demo data, not certified financial, tax, or production use. See limitations below.

## About the creator and AI-assisted development

**Iron Crow — Unity Game Developer & AI-Assisted Software Engineer**

My primary professional specialization is game development in Unity. I engineered this project: I defined its concept, requirements, intended workflows, feature roadmap, and overall direction. The software implementation and coding were carried out with the assistance of OpenAI's GPT models under my direction. This is part of my ongoing exploration of how AI can help a creator apply engineering and design skills beyond game development.

The projects in my GitHub portfolio are AI-assisted creations. My goal is to demonstrate the collaboration between human project engineering, domain exploration, and GPT-assisted implementation, while being transparent about the origin of the code and the limitations of its verification.

**Project engineering and direction:** Iron Crow ([3dironworlds-debug](https://github.com/3dironworlds-debug))  
**Coding and implementation assistance:** OpenAI GPT / ChatGPT

This is an independent project, not an official OpenAI product or endorsement.

## Implemented modules

| Area | Included functionality |
|---|---|
| Accounting | Chart of accounts, journal entries, opening balances, trial balance, ledger, balance sheet, receivables/payables |
| Sales & purchasing | Sales and purchase invoices, returns, invoice cancellation and reversal workflows |
| POS | Product search, barcode input, discounts, held sales, shifts, printable HTML receipts |
| Inventory | Stock movements, stock alerts, costing and inventory valuation reports |
| Treasury | Cash/bank records, receipts/payments, checks and due-date reports |
| Management | Parties, products, users and roles, activity logs, numbering, backup and restore |
| Reporting | Report center, sales by party, profitability, CSV and Excel export |
| AI assistance | Optional user-triggered audit analysis via a configurable OpenAI-compatible local endpoint |
| Localization | Persian (RTL) and English (LTR), persisted language selection, localized interface, diagnostics and printable templates |

## Quick start (Windows)

Install Python 3.11 or 3.12. From the repository directory in PowerShell:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe run_app.py --lang en
```

For Persian, use `--lang fa`, or select **فارسی** on the login screen. The **Language / زبان** menu also switches languages after a confirmed application restart. The saved preference is used when the program is launched without `--lang`.

On the first launch the application creates a fresh SQLite database containing sample records. The original project's demo login is `admin` / `admin123`. Other seeded demo accounts are `accountant` / `accountant123` and `cashier` / `cashier123`. **Do not use these passwords or the demo database for real business data.** Change all default passwords in User management before any non-demo evaluation. The password field is no longer prefilled.

No original customer records, license file, exported reports, backups or local settings are shipped. New runtime data are stored under `data/` (ignored by Git). The data directory can be overridden with `HALO_DATA_DIR` for isolated testing. Back up any existing database separately before trying this edition; use an isolated copy, not the original financial database.

## Local AI (optional)

The default endpoint is `http://127.0.0.1:8080/v1/chat/completions`. Set the model ID and endpoint in Settings to match your own local OpenAI-compatible server. Accounting workflows do not require an LLM. AI review sends the selected record to the configured endpoint and stores its response in the local audit log; never send sensitive data to an untrusted endpoint. Model responses are advisory, not authoritative financial decisions. The requested response language follows the selected UI language.

## Translation and data integrity

Both languages use the same accounting implementation and database schema. Language selection changes presentation rather than record IDs, internal status codes, monetary values or persisted descriptions. Existing Persian account names, sample data, generated accounting narratives and user-entered data are not automatically translated; editable names can be changed manually where supported. CSV/Excel fields retain stable schema keys, and the fiscal calendar and rial-oriented conventions of the original project are retained. Some Qt-native strings depend on installed Qt translations. See [localization details](docs/LOCALIZATION.md).

## Tests

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m pytest -q
```

Tests isolate runtime data in a temporary directory. The original suite contains 35 tests. During packaging, 12 original tests passed; 23 Qt-dependent tests could not run because PySide6 was unavailable in the build environment. Six added bilingual/integration tests passed, including a real purchase invoice and journal transaction with both print languages. Qt window construction, visual appearance and actual local AI endpoint still require verification. GitHub Actions is configured to execute the tests and GUI smoke test with PySide6 installed; no successful remote run is claimed.

For real screenshots after installing PySide6:

```powershell
.\.venv\Scripts\python.exe tools\capture_screenshots.py
```

The script uses a separate temporary demo database. Artwork above is an identity graphic, not a screenshot. Screenshots are not included until the actual interface can be rendered.

## Known limitations

- This is an early-stage accounting desktop project, not validated against IFRS, local tax regulations, e-invoicing mandates, or production accounting requirements. The current date conventions and currency model are Iran-oriented.
- SQLite is the implemented backend. The MySQL adapter, mobile edition and some roadmap actions remain planned or scaffolding, not completed features.
- The inherited trial/activation system uses a public prototype signing secret and is not a secure commercial licensing mechanism. Do not reuse it for commercial licensing.
- Further security, financial calculation, concurrency, backup/restore, permissions, and end-to-end workflow review is required before real use. Default demo credentials must not be used in production.
- No live model server or real Qt desktop was available during this packaging run. AI output quality and GUI behavior have not been certified.

## License

Released under the [MIT License](LICENSE).
