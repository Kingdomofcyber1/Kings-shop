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
