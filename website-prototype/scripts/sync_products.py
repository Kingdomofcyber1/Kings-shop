#!/usr/bin/env python3
"""Copy ONLY sanitized public payload, split: data/index.json (no descriptions)
+ data/details-<category>.json (id->description, on demand). Refuses raw catalogue."""
import json,sys,pathlib,re,collections
src=pathlib.Path(sys.argv[1]) if len(sys.argv)>1 else pathlib.Path.home()/"workspace/goals/king-s-shop-telegram-supplier-stock/hidden_files/website-auto-sync/public-products.json"
data=json.loads(src.read_text(encoding="utf-8"))
allowed={"account_type","added_ts","available","description","duration","featured_rank","id","name_ar","name_en","selling_price_egp","summary_ar","warranty"}
catmap={"ai":"AI","design":"Design","entertainment":"Entertainment","services":"Services","api":"API","games":"Games","steam":"Games","topup":"Games","esim":"eSIM","visa":"Visa","giftcards":"Gift Cards"}
cats=data.get("categories",{}); out=[]; details=collections.defaultdict(dict)
for p in data["products"]:
    extra=set(p)-allowed
    if extra: raise SystemExit(f"refusing non-allowlisted fields: {sorted(extra)}")
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,120}",str(p.get("id",""))): raise SystemExit("bad id")
    q={k:v for k,v in p.items() if k!="description"}
    q["summary_ar"]=str(q.get("summary_ar") or "")[:160]
    q["category"]=catmap.get(cats.get(p["id"],"services"),"Services"); out.append(q)
    slug=re.sub(r"[^a-z0-9]+","-",q["category"].lower()).strip("-")
    if p.get("description"): details[slug][p["id"]]=str(p["description"])[:4000]
payload={"brand":"Kings Shop","order_url":"https://t.me/kings_shop_helper_bot","product_count":len(out),"available_count":sum(1 for p in out if p["available"]),"products":out}
dest=pathlib.Path(__file__).resolve().parent.parent/"data"; dest.mkdir(exist_ok=True)
(dest/"index.json").write_text(json.dumps(payload,ensure_ascii=False,separators=(",",":")),encoding="utf-8")
for slug,m in sorted(details.items()):
    (dest/f"details-{slug}.json").write_text(json.dumps(m,ensure_ascii=False,separators=(",",":")),encoding="utf-8")
print(f"synced {len(out)} products, {payload['available_count']} available, index {(dest/'index.json').stat().st_size} bytes, {len(details)} detail files")
