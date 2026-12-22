#!/usr/bin/env python3
import pathlib,re
root=pathlib.Path(__file__).resolve().parent.parent
html=(root/"index.html").read_text(); js=(root/"assets/app.js").read_text()
assert "innerHTML" not in js and "insertAdjacentHTML" not in js and "document.write" not in js
assert "textContent" in js and "replace(/[^a-zA-Z0-9_-]/g" in js
assert "script-src 'self'" in html and "noindex" in html and "no-referrer" in html
assert "<form" not in html
assert not re.search(r"<script[^>]+src=[\"']https?://",html)
assert "window.top!==window.self" in js
print("attack check OK: XSS/link/CSRF/clickjacking/supply-chain controls present")
assert "object-src 'none'" in html and "worker-src 'none'" in html
assert "data-persona=\"student\"" in html and "class=\"trust\"" in html
assert "^[a-z0-9_-]{1,32}$" in js and "slice(0,4000)" in js and "AbortController" in js
assert 'id="availableOnly" type="checkbox" checked' in html
print("deep attack check OK: CSP/persona/trust/source/description/timeout controls present")
