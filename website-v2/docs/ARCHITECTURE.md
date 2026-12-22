# Kings Shop Web v2 architecture

## Decision
- **React + Vite + TypeScript + CSS design tokens**: installable PWA, mobile bottom nav, offline shell/catalogue cache, AR RTL/EN LTR, EGP/USD.
- **Node.js API adapter**: Telegram Login hash verification, abuse firewall, future Supabase writes. Secrets server-only.
- **Python**: sanitized catalogue sync + leak/security audit, fail closed.
- **C++**: benchmark only. Filtering 1,308 products is already instant in JS; shipping WASM now would add download/build complexity without proven benefit. Revisit at 50k+ rows or fuzzy ranking.
- **C#**: customer/API contract companion only. A second .NET backend now would duplicate Node, hosting and auth. Revisit if Ali later wants ASP.NET admin/service.
- **CSS animation**: original crown-ring/grid background, transform/opacity only, reduced-motion off. No external animation asset/license risk. Researched: Motion MIT, GSAP free proprietary license, Lottie player MIT + Lottie Simple License assets, Rive runtime MIT/editor limits. CSS wins for background performance.

## Database recommendation
**Supabase Free first**: Postgres, Auth, RLS, Edge Functions; researched limits 500MB DB, 50k MAU, 1GB storage, 5GB egress, pauses after 1 week inactivity. Customer identity = Telegram ID verified server-side -> stable `KS-<telegram_id>` code. Browser gets no service key and no anon customer policies.
Alternatives: Firebase Spark (1GiB Firestore, 50k reads/20k writes/day, no Functions/Storage on Spark), Appwrite Free (75k MAU, pauses), Turso Free (5GB SQLite, no auth/backend). Supabase fits relational customers/orders and bot linking best.

## Bot link
Now: deep links `product_<id>_src_web_v2`, `restock_<id>`, `weblink_<device>`. Real account link needs backend: Telegram Login Widget domain set in BotFather + Node/Edge verification + Supabase upsert. Never verify hash in browser, never store passwords.

## Firewall
Login 8/15m, register 5/h, order 12/10m, proof 6/30m, API 120/m per coarse IP+UA; exponential lockout, honeypot, timing trap, 16KB body cap, challenge flag after 70% quota. Production challenge: Cloudflare Turnstile free widget after Ali creates site keys; verify token server-side. No canvas fingerprinting. Bot side must keep existing per-sender flood gate, owner-only sensitive callbacks, payment-proof preliminary + Ali confirmation, duplicate proof fingerprint. Alerts: only repeated blocks/payment abuse, batched, no customer PII in public logs.

## Needs Ali setup
1. Create Supabase project (free), run `supabase/schema.sql`.
2. Choose API host (Supabase Edge Functions recommended) and set server secrets there, never chat/GitHub.
3. BotFather `/setdomain` for final domain.
4. Optional Turnstile site/secret keys.
5. Approve official launch before removing noindex/replacing current site.

## Update 2026-12-22 15:00 EET
- Dependencies: React/ReactDOM 19.3.1, Vite 8.4.5, plugin-react 6.4.0, TypeScript 7.1.2, types React 19.3.4 / ReactDOM 19.3.0. Local Node 24.22.1 (not claimed updated); production should use latest patched LTS.
- npm audit endpoint was policy-denied (403), so no audit pass is claimed. Use Dependabot/OSV in CI.
- You.com search succeeded via connector for React/Vite/TypeScript/Supabase PWA security; useful pattern: deny-by-default RLS, PII-free schema, CI typecheck/unit/RLS/build.
- Google AI Studio free limits vary by project/model and dashboard; free content may be reviewed, so anonymized architecture/code critique only.
- Product images: 52 currently available products have Gemini-APPROVED AR+EN posters whose printed prices match catalogue. Optimized WebP data chunks load lazily by category/detail; other products keep letter mark until approved original/poster exists. No supplier images/leaks.
- Product sheet: duration, account type, category, availability honesty, manual delivery, warranty, region/compatibility/variant confirmation in bot.
- Catalogue refreshes every 5 minutes while page visible and shows update time.
- Payments explained: InstaPay, Vodafone Cash, Telda, MyFawry for EGP; Binance Pay for USD/USDT/international. Exact transfer details/order code stay in bot; proof preliminary, Ali personal confirmation before delivery.
