# Security Policy

This is the public home for Kings Shop tools and workflows. Privacy is a top priority.

## Never publish

- Customer, supplier, payment, credential, or personal data
- Bot tokens, API keys, passwords, `.env` files, or private exports (CSV/XLSX)
- Screenshots or logs containing private information

Secrets live in environment variables only. Copy `.env.example` to `.env` locally and fill in your own values; `.env` is git-ignored.

## Reporting

Open a GitHub Issue for bugs or suggestions using dummy data only. If you believe a secret was exposed, do not paste it in an issue — say only that a secret may have been exposed so it can be rotated immediately.

## Contributing

Small, safe improvements are welcome: documentation, dummy-data examples, and tests. Keep changes focused and never add real shop data.
