# Kings Shop — one final website
Canonical: https://kingdomofcyber1.github.io/Kings-shop/website/
Old website-prototype and website-v2-app redirect here.
Architecture: React+Vite+TypeScript+CSS PWA (catalogue-first, AR/EN, EGP/USD, favourites, images/details/payment), Python sanitized catalogue sync/audit, Node firewall/API adapter, C++ benchmark only, C# contract only. Supabase/Telegram Login deferred until account setup; no fake passwords.
Automation: `python3 scripts/maintenance_final.py publish` hourly sync+build+tests+publish+live verify; health 15m; improve 2h. Routine silent, failures/decisions only.
Known: GitHub Pages no security headers; CSP meta + frame protections where possible; noindex until Ali says official/index.
