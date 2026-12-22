# Website prototype — version comparison and hybrid (2026-12-22)

Roles: developer / hacker / customer / owner. Evidence: commits, Ali's mobile
screenshots (14:01, 14:09 x2), live code, viewport matrix, attack checks.

## Versions
- V1 `69cb54f` navy dark cards/pills/emoji. Mobile: sort+budget clipped off-screen,
  huge trust card, categories wrapped 3 rows, products below the fold.
- V2 `4263d5c`+`a5a106a` charcoal/amber, personas, trust steps, available-only,
  device profile. Mobile fixed clipping but sticky filter bar ate half the screen,
  giant native checkbox, huge product cards. Ali: "still looks AI", filter bar annoying.
- V3 `d825227` light editorial paper, dense list, compact filter panel, masthead,
  footer channels. Ali: "worse" — beige/paper dull for a games/AI store, serif
  mismatch with Arabic, monogram tiles cheap, weak black CTAs.

## Scores /10 (design, trust, mobile, catalogue, conversion, security)
- V1: 5, 6, 3, 5, 6, 8 = 33/60
- V2: 6, 7, 5, 6, 7, 9 = 40/60
- V3: 6, 8, 8, 9, 6, 9 = 46/60 (best structure, weakest identity/conversion)
- Hybrid: V2 identity + V3 structure, target 8,8,8,9,8,9

## Hybrid choices (best of each)
- From V2: charcoal + amber identity, gold price/CTA pop, personas, trust steps,
  available-only default, device-only profile, hardened CSP/allowlist.
- From V3: dense catalogue list rows, compact sticky search+filters-toggle+order,
  collapsible filter panel, small custom checkbox, masthead/section nav,
  featured real product, footer with all channels, Steam band.
- From V1: nothing visual kept except clear single order CTA (already in V2/V3).
- New: rectangular 8px radius (no pills), no emoji, Latin digits in prices for
  fast scanning, gold top-border featured card, category underline tabs.

## Hacker pass (own prototype only)
- XSS sinks: no innerHTML/eval/document.write/inline handlers; textContent only.
- CSP strict, no external scripts/fonts/trackers; links only official channels.
- Data: allowlisted fields only; no supplier/buy_from/email/phone; unique ids;
  prices positive/null; 1,308 products / 818 available computed in browser.
- Residual: GitHub Pages cannot set security headers (clickjacking) — frame-busting
  present; production host needs custom headers. products.json ~2MB, split later.
- Still noindex until Ali approves official launch.
