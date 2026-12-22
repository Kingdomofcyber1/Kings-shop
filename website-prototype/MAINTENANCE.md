# Website maintenance
- `python3 scripts/maintenance.py sync` — backup (keep 10) + sanitized split sync + validate + security/attack tests.
- `python3 scripts/maintenance.py check [--device]` — validate + tests + live uptime/counts/links; `--device` adds 18-device viewport matrix.
- `python3 scripts/maintenance.py publish` — sync, copy changed files to publish dir, GitHub push-files, verify live (retry ~2min).
- `python3 scripts/maintenance.py rollback` — restore newest local backup and republish.
Data: `data/index.json` (~746KB, no descriptions) + `data/details-<category>.json` on demand. Old `data/products.json` (2MB) no longer fetched.
Scheduled: hourly sync+publish, 15-min health check, 2-hour improvement loop — report failures/decisions only.
Known: GitHub Pages cannot set security headers (clickjacking residual, frame-busting present); noindex until Ali approves official launch.
