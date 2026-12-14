#!/usr/bin/env python3
"""Internal Kings Shop free-API signals runner.

Signals/leads only: never writes catalogue/freebies, never prices/posts,
never sends customer/supplier data. Domain check sends domain only.
Outputs latest.json/latest.md under goal hidden_files/free-api-signals/.
"""
from __future__ import annotations
import argparse, json, re, sys
from datetime import datetime, timezone
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import kings_free_apis as api

OUT = Path.home()/"workspace/goals/1000-king-s-shop/hidden_files/free-api-signals"
FREEBIES = Path.home()/"workspace/custom-connectors/custom.telegram/freebies.json"
PUBLIC_QR = {
 "bot":"https://t.me/kings_shop_helper_bot",
 "channel_ar":"https://t.me/Kings_Shop_1111",
 "channel_en":"https://t.me/KingsShopEN",
}

def norm(s): return re.sub(r'[^a-z0-9]+',' ',str(s or '').lower()).strip()

def freebies_signal():
    known=set()
    try:
        d=json.loads(FREEBIES.read_text())
        for i in d.get('items',[]):
            for k in ('name','name_en','id'): known.add(norm(i.get(k)))
    except Exception: pass
    blob=api.gamerpower_giveaways('pc'); leads=[]
    for g in blob['data'] if isinstance(blob['data'],list) else []:
        title=g.get('title','')
        if norm(title) in known: continue
        leads.append({k:g.get(k) for k in ('title','platforms','end_date','open_giveaway_url','worth','type')}|{'status':'lead_needs_official_egypt_deadline_halal_verification'})
    f2p=api.freetogame_list('pc')
    return {'provider':blob['provider'],'attribution':blob['attribution'],'from_cache':blob['from_cache'],
            'new_leads':leads[:20],'new_lead_count':len(leads),
            'f2p_count':len(f2p['data']) if isinstance(f2p['data'],list) else None,
            'f2p_attribution':f2p['attribution'],'note':'F2P is not free-to-keep; leads never auto-post'}

def deals_signal():
    blob=api.cheapshark_deals(10)
    deals=[{k:d.get(k) for k in ('title','salePrice','normalPrice','savings','dealRating','redirect_url')} for d in blob['data']]
    return {'provider':blob['provider'],'attribution':blob['attribution'],'from_cache':blob['from_cache'],'deals':deals,
            'note':'market signal only; not supplier cost; user links must be redirect_url'}

def currency_signal():
    usd=api.usd_rates(); eur=api.frankfurter_rate('EUR','USD'); btc=api.crypto_signal()
    egp=(usd['data'].get('rates') or {}).get('EGP')
    return {'usd_egp_reference':egp,'working_rate_ali':57,'attribution':usd['attribution'],
            'updated':usd['data'].get('time_last_update_utc'),'from_cache':usd['from_cache'],
            'eur_usd':(eur['data'].get('rates') or {}).get('USD'),
            'btc_usd':((btc['data'].get('quotes') or {}).get('USD') or {}).get('price'),
            'note':'signal only; never auto-changes Ali working rate/prices/catalogue'}

def qr_signal():
    return {name:str(api.qr_png(url)) for name,url in PUBLIC_QR.items()}

def domain_signal(value):
    blob=api.email_domain_check(value)
    return {'domain':value.rsplit('@',1)[-1].lower(),'data':blob['data'],'attribution':blob['attribution'],
            'note':'domain only sent; disposable signal does not prove mailbox'}

def run(parts):
    result={'generated_at':datetime.now(timezone.utc).isoformat(),'parts':{}}
    for p in parts:
        try: result['parts'][p]=globals()[f'{p}_signal']()
        except Exception as e: result['parts'][p]={'error':str(e)}
    OUT.mkdir(parents=True,exist_ok=True)
    (OUT/'latest.json').write_text(json.dumps(result,ensure_ascii=False,indent=2))
    lines=['# Free API signals (internal, leads only)','',f"Generated: {result['generated_at']}",'']
    for p,v in result['parts'].items():
        lines += [f'## {p}']
        if 'error' in v: lines.append(f"- ERROR: {v['error']}")
        elif p=='freebies': lines.append(f"- New GamerPower leads vs freebies.json: {v['new_lead_count']}; F2P count: {v['f2p_count']}; attribution: {v['attribution']}")
        elif p=='deals': lines += [f"- {d['title']}: {d['salePrice']} (was {d['normalPrice']}) {d['redirect_url']}" for d in v['deals'][:5]]
        elif p=='currency': lines.append(f"- USD/EGP reference {v['usd_egp_reference']} vs Ali working 57; EUR/USD {v['eur_usd']}; BTC/USD {v['btc_usd']}; {v['attribution']}")
        elif p=='qr': lines += [f"- {k}: {path}" for k,path in v.items()]
        lines.append('')
    (OUT/'latest.md').write_text('\n'.join(lines))
    return result

def main():
    ap=argparse.ArgumentParser(); ap.add_argument('cmd',choices=['all','freebies','deals','currency','qr','domain'])
    ap.add_argument('value',nargs='?'); a=ap.parse_args()
    if a.cmd=='domain':
        if not a.value: ap.error('domain value required')
        print(json.dumps(domain_signal(a.value),ensure_ascii=False,indent=2)); return 0
    parts=['freebies','deals','currency','qr'] if a.cmd=='all' else [a.cmd]
    print(json.dumps(run(parts),ensure_ascii=False,indent=2)); return 0
if __name__=='__main__': raise SystemExit(main())
