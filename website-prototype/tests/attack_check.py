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
