# Localization

Original Persian literals remain the source of translation. The English catalog maps presentation strings and diagnostic fragments, including formatted text fragments. `tr()` preserves the source if no entry is found. `tr_message()` translates known diagnostic fragments while keeping unrecognized details. The program chooses a single active language at startup and does not change it mid-session; language selection saves a preference then restarts with user confirmation.

Resolution order: `--lang fa|en`, `HALO_LANGUAGE`, `data/language.json`, English default. `HALO_DATA_DIR` optionally selects an isolated directory. Qt layout and locale follow the selected language. Qt-native controls depend on bundled translation files. Use both `fa` and `en` when adding a new user-facing literal; add its English translation to `app/translations/en.json` and run the catalog test.

Database schema, primary keys, stable statuses, financial values, recorded narratives, existing demo/master-data labels and export keys remain unchanged. This is not automatic translation of business records, a calendar conversion or a currency conversion. Human review of the new English layout, wording and dialog sizing remains necessary.

Version 0.1.1 candidate: six selection controls now display localized business-code labels while retaining original codes as item data. Account, party and product tables retain the original code in UserRole. Other dynamic status displays and native Qt translations still require review.

Follow-up: selected built-in labels are localized only when their original identifier and original text both match. Custom labels are preserved; an exact recreation of a built-in identifier and label is indistinguishable from the original without provenance metadata. Dashboard account types and the status bar are localized. Windows screenshot capture uses the native platform. Demo credentials remain a development-preview limitation; do not use this build with real financial data.
