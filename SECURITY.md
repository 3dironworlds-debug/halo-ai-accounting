# Security and responsible use

This development preview must not be treated as a certified accounting or commercial licensing system. Report issues privately through GitHub's private vulnerability reporting if enabled; otherwise contact the repository owner through an available private channel. Do not post real account data, passwords, license files, database backups, tokens or AI audit logs in public issues.

- Sample credentials are intentionally documented for isolated demo use only; change them before any non-demo evaluation. The original role and password management are not an independently audited authorization system.
- The inherited prototype license mechanism uses a public static secret; it is not a secure licensing solution.
- The optional AI review sends record details to the configured server and saves responses locally. Only use a trusted endpoint and review data-sharing implications. AI results are advisory.
- `data/`, databases, logs, generated outputs, backups, credentials and local environment files are excluded from version control. The release package omits the uploaded project's original data.
- Print template fields are HTML-escaped where updated; full input/output and webview security auditing remains outstanding.
- Back up data and test restoration in an isolated copy. Do not use this preview as the sole financial record of a business.
