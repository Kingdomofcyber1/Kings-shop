# Authorized attack test — Kings Shop prototype (own site only)

Date: 2026-12-22. Scope: local static prototype only; no third-party targets.

## Attacks tried
- Stored/reflected XSS via product name/description/search (`<script>`, `onerror`, `javascript:`): rendered only via `textContent`; search is never inserted as HTML; CSP `script-src 'self'`; no inline scripts/handlers. PASS after fix.
- Link injection via product id (`../`, `javascript:`, quotes): id stripped to `[A-Za-z0-9_-]`, order host fixed to t.me. PASS.
- Data leak: allowlist fields only; scans for supplier/cost/phone/email/secret patterns = 0. PASS.
- CSRF: no forms, cookies, auth, or state-changing requests; only GET links to bot. N/A/PASS.
- Clickjacking: GitHub Pages cannot set X-Frame-Options/CSP headers and meta frame-ancestors is ignored by browsers, so added frame-busting + hide-on-block. Residual: header-level protection needs a host with custom headers (e.g. Cloudflare/Netlify) before production.
- Supply chain/dependencies: zero external scripts/fonts/trackers/packages. PASS.
- Secrets: pattern scan clean; sync script refuses non-allowlisted fields. PASS.
- DoS/input: search capped 120 chars, render paginated 48, budget numeric. PASS.
- Privacy: localStorage stores only language/currency; referrer no-referrer; prototype noindex until Ali approves. PASS.

## Skills research
Searched GitHub for OWASP/static-security skills. OWASP CheatSheetSeries is the authoritative reference; smaller pentest skills had unclear licenses, so none were copied/installed. Applied OWASP guidance concepts only.

## Retest
`python3 tests/security_check.py && python3 tests/attack_check.py && node --check assets/app.js`

## Round 2 — live prototype attack + improvement (2026-12-22)
- Reflected XSS via `?src=`/`?q=` payloads in headless Chromium: no script execution, no injected nodes; source/category/query allowlisted and rendered as text/values only. PASS.
- DOM/stored XSS, CSP bypass, link/open-redirect: no innerHTML/eval/inline handlers/external assets; CSP now also object/worker/manifest none + upgrade-insecure-requests; bot host fixed, product/source ids allowlisted. PASS.
- Data leak/secrets/path traversal: allowlist fields only, supplier/cost/customer scans clean, unique ids, counts recomputed in browser from products (1,308 total / 818 available), prices positive or null. PASS.
- Client DoS/performance: search debounced + precomputed normalized haystack, 48-card pagination, content-visibility, description capped 4,000 chars, fetch timeout 15s + no-cache. Residual: products.json ~2.0MB (Pages gzip helps); split/lazy descriptions is next optimization.
- Clickjacking residual unchanged: GitHub Pages cannot set frame headers; frame-busting present, production host with custom headers recommended before official launch.
- Improvements: persona shortcuts (student/gamer/designer/developer) with source tags, trust/SLA 3-step section, available-only default retained, unavailable = notify label, currency-aware budget, Arabic-normalized search, shareable validated URL filters, clear filters, dialog focus return/aria, mobile touch targets/reduced motion.
- Local retest: security_check + attack_check + node --check + headless Chromium mobile screenshot/DOM (Games available 407 results, source tag + product deep links present).
