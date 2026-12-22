# Stack choices (right tool per layer, no bloat)
- HTML/CSS/vanilla JS frontend: static catalogue + bot checkout; zero dependencies,
  no build step, CSP-friendly. TypeScript rejected for now: adds a build pipeline
  for ~12KB of JS; revisit if the app grows stateful (cart/account pages).
- Python: catalogue sync (allowlist), security/attack checks, CDP viewport matrix.
  Already the shop's automation language; stdlib only, nothing to install.
- Shell/YAML CI: GitHub Actions runs the Python checks + viewport matrix on push.
- SQL: not needed — no server, no user data stored; catalogue is a sanitized JSON
  snapshot, orders live in the Telegram bot's SQLite.
- Rust/Go/WASM: no proven benefit for a static page; would add toolchain weight.
  Revisit only for a real backend (auth verifier / payments) where Go is the pick.
- Auth: GitHub Pages cannot verify secrets, so no fake password accounts. Current
  login is a device-only profile (wishlist/preferences, clearly labelled). Real
  options when Ali approves a backend: Telegram Login (best fit, bot already the
  account), Supabase/Firebase free tiers (need project + keys + verifier endpoint).
