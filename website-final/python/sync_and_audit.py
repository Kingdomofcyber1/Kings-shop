#!/usr/bin/env python3
"""Sync sanitized catalogue into v2 and fail closed on leaks/abuse config drift."""
import json,pathlib,re,sys
ROOT=pathlib.Path(__file__).resolve().parent.parent
SRC=pathlib.Path.home()/"workspace/kings-shop-website/data"
for p in SRC.glob("*.json"):
    if p.name=="products.json": continue
    (ROOT/"public/data"/p.name).write_bytes(p.read_bytes())
idx=json.loads((ROOT/"public/data/index.json").read_text(encoding="utf-8"))
assert idx["product_count"]==len(idx["products"])
assert idx["available_count"]==sum(p["available"] for p in idx["products"])
allowed={"account_type","added_ts","available","duration","featured_rank","id","name_ar","name_en","selling_price_egp","summary_ar","summary_en","warranty","category"}
assert all(set(p)<=allowed for p in idx["products"])
blob="".join(p.read_text(encoding="utf-8",errors="ignore") for p in ROOT.rglob("*") if p.is_file() and p.suffix in {".ts",".tsx",".js",".mjs",".py",".css",".html"} and "node_modules" not in str(p) and "dist" not in str(p) and p.name!="sync_and_audit.py")
for bad in ["buy_from","supplier_notes","cost_usd","dangerouslySetInnerHTML","innerHTML","eval("]:
    assert bad not in blob,bad
assert not re.search(r"(?i)(bot[_-]?token|service[_-]?role|secret[_-]?key)\s*=\s*['\"][^'\"]+",blob)
base="https://kingdomofcyber1.github.io/Kings-shop/website/"
urls=[base]+[base+"?product="+p["id"] for p in idx["products"] if p["available"]]
sitemap='<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'+"\n".join(f"<url><loc>{u}</loc></url>" for u in urls)+"\n</urlset>\n"
(ROOT/"public/sitemap.xml").write_text(sitemap,encoding="utf-8")
(ROOT/"public/robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {base}sitemap.xml\n",encoding="utf-8")
print(f"OK sync+audit {idx['product_count']} products {idx['available_count']} available")
