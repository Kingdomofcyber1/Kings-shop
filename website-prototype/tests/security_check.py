#!/usr/bin/env python3
import json,pathlib,re,sys
root=pathlib.Path(__file__).resolve().parent.parent
files=[p for p in root.rglob("*") if p.is_file() and ".git" not in p.parts]
text="\n".join(p.read_text(encoding="utf-8",errors="ignore") for p in files if p.suffix in {".html",".js",".css"})
data=json.loads((root/"data/index.json").read_text(encoding="utf-8"))
allowed={"account_type","added_ts","available","duration","featured_rank","id","name_ar","name_en","selling_price_egp","summary_ar","warranty","category"}
assert all(set(p)<=allowed for p in data["products"]), "non-allowlisted field"
for bad in ["buy_from","supplier_notes","cost_usd","innerHTML","eval(","document.write"]:
    assert bad not in text, bad
assert not re.search(r"(ghp_|github_pat_|sk-[A-Za-z0-9]{20,}|AKIA[0-9A-Z]{16})",text), "secret-like token"
assert "Content-Security-Policy" in text and "textContent" in text
assert data["product_count"]==len(data["products"])
print(f"security check OK: {len(data['products'])} products, {data['available_count']} available")

assert (root/"data/index.json").stat().st_size<900000, "index too big"
assert len(list((root/"data").glob("details-*.json")))>=5
