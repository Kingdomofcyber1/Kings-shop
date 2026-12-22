#!/usr/bin/env python3
"""Copy ONLY the sanitized public payload into the website data file.
Usage: sync_products.py [path-to-public-products.json]
Never point this at the raw catalogue: it refuses non-allowlisted fields."""
import json,sys,pathlib
src=pathlib.Path(sys.argv[1]) if len(sys.argv)>1 else pathlib.Path.home()/"workspace/goals/king-s-shop-telegram-supplier-stock/hidden_files/website-auto-sync/public-products.json"
data=json.loads(src.read_text(encoding="utf-8"))
allowed={"account_type","added_ts","available","description","duration","featured_rank","id","name_ar","name_en","selling_price_egp","summary_ar","warranty"}
catmap={"ai":"AI","design":"Design","entertainment":"Entertainment","services":"Services","api":"API","games":"Games","steam":"Games","topup":"Games","esim":"eSIM","visa":"Visa","giftcards":"Gift Cards"}
cats=data.get("categories",{})
out=[]
for p in data["products"]:
    extra=set(p)-allowed
    if extra: raise SystemExit(f"refusing non-allowlisted fields: {sorted(extra)}")
    q=dict(p); q["category"]=catmap.get(cats.get(p["id"],"services"),"Services"); out.append(q)
payload={"brand":"Kings Shop","order_url":"https://t.me/kings_shop_helper_bot","product_count":len(out),"available_count":sum(1 for p in out if p["available"]),"products":out}
dest=pathlib.Path(__file__).resolve().parent.parent/"data"/"products.json"; dest.parent.mkdir(exist_ok=True)
dest.write_text(json.dumps(payload,ensure_ascii=False,separators=(",",":")),encoding="utf-8")
print(f"synced {len(out)} products, {payload['available_count']} available -> {dest}")
