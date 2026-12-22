#!/usr/bin/env python3
"""Kings Shop website maintenance: sync / check / publish / rollback.
Report-only-failures: prints OK summary; exit 1 + FAIL lines on problems.
Publish uses GitHub connector push-files (approval may be required by runtime)."""
import argparse,hashlib,json,pathlib,shutil,subprocess,sys,time,urllib.request,urllib.error
ROOT=pathlib.Path(__file__).resolve().parent.parent
PUB=pathlib.Path.home()/"workspace/kings-shop-website-publish"
LIVE="https://kingdomofcyber1.github.io/Kings-shop/website-prototype/"
STATE=ROOT/"maintenance-state.json"; BACKUPS=ROOT/"backups"
PUBLISHABLE=["index.html","README.md","MAINTENANCE.md","STACK.md","VERSION-COMPARISON.md","SECURITY-ATTACK-REPORT.md",
 "assets/app.js","assets/style.css","assets/crown.svg","scripts/sync_products.py","scripts/maintenance.py",
 "tests/security_check.py","tests/attack_check.py","tests/viewport_matrix.py","ci/website-checks.yml"]
def data_files(): return sorted(str(p.relative_to(ROOT)) for p in (ROOT/"data").glob("*.json") if p.name!="products.json")
def sha(p): return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
def run(cmd,**kw): return subprocess.run(cmd,capture_output=True,text=True,**kw)
def backup(tag):
    d=BACKUPS/f"{tag}-{time.strftime('%Y%m%d-%H%M%S')}"; d.mkdir(parents=True,exist_ok=True)
    for rel in PUBLISHABLE+data_files():
        s=ROOT/rel
        if s.exists(): t=d/rel; t.parent.mkdir(parents=True,exist_ok=True); shutil.copy2(s,t)
    keep=sorted(BACKUPS.iterdir())[-10:]
    for old in sorted(BACKUPS.iterdir()):
        if old not in keep: shutil.rmtree(old)
    return d
def validate():
    fails=[]
    idx=json.loads((ROOT/"data/index.json").read_text(encoding="utf-8"))
    ps=idx["products"]; ids=[p["id"] for p in ps]
    if len(ids)!=len(set(ids)): fails.append("duplicate product ids")
    if idx["product_count"]!=len(ps): fails.append("product_count mismatch")
    if idx["available_count"]!=sum(1 for p in ps if p["available"]): fails.append("available_count mismatch")
    allowed={"account_type","added_ts","available","duration","featured_rank","id","name_ar","name_en","selling_price_egp","summary_ar","warranty","category"}
    if any(set(p)-allowed for p in ps): fails.append("non-allowlisted field in index")
    blob="".join((ROOT/f).read_text(encoding="utf-8",errors="ignore") for f in ["index.html","assets/app.js","assets/style.css"])
    for bad in ["buy_from","supplier_notes","cost_usd","innerHTML","eval("]:
        if bad in blob: fails.append(f"forbidden token {bad}")
    size=(ROOT/"data/index.json").stat().st_size
    if size>900_000: fails.append(f"index.json too big {size}")
    return fails,idx,size
def tests(device=False):
    out=[]
    for t in ["tests/security_check.py","tests/attack_check.py"]:
        r=run([sys.executable,str(ROOT/t)]); out.append(r.stdout.strip() or r.stderr.strip())
        if r.returncode: return False,out
    r=run(["node","--check",str(ROOT/"assets/app.js")])
    if r.returncode: return False,out+[r.stderr]
    if device:
        r=run([sys.executable,str(ROOT/"tests/viewport_matrix.py")],timeout=600)
        out.append((r.stdout+r.stderr).strip()[-500:])
        if r.returncode: return False,out
    return True,out
def fetch(url,timeout=20):
    req=urllib.request.Request(url,headers={"User-Agent":"KingsShop-maintenance"})
    t=time.time()
    with urllib.request.urlopen(req,timeout=timeout) as r:
        return r.status,r.read(),round((time.time()-t)*1000)
def check_live():
    fails=[]; info={}
    try:
        st,body,ms=fetch(LIVE); info["live_ms"]=ms; info["live_bytes"]=len(body)
        if st!=200: fails.append(f"live HTTP {st}")
        if b"Kings Shop" not in body: fails.append("live marker missing")
        st,body,ms=fetch(LIVE+"data/index.json"); live=json.loads(body)
        local=json.loads((ROOT/"data/index.json").read_text(encoding="utf-8"))
        info["live_products"]=live["product_count"]; info["live_available"]=live["available_count"]
        if live["product_count"]!=local["product_count"]: fails.append("live/local product count differ (sync pending?)")
    except Exception as e: fails.append(f"live check error: {e}")
    for url in ["https://t.me/kings_shop_helper_bot","https://t.me/Kings_Shop_1111","https://discord.gg/rAF735xDK3"]:
        try:
            st,_,_=fetch(url,15)
            if st>=400: fails.append(f"link {url} HTTP {st}")
        except urllib.error.HTTPError as e:
            if e.code>=400: fails.append(f"link {url} HTTP {e.code}")
        except Exception as e: fails.append(f"link {url} error {e}")
    return fails,info
def cmd_sync(args):
    b=backup("pre-sync")
    r=run([sys.executable,str(ROOT/"scripts/sync_products.py")])
    print(r.stdout.strip() or r.stderr.strip())
    if r.returncode: print("FAIL sync; backup",b); return 1
    fails,idx,size=validate(); ok,out=tests(args.device)
    print("\n".join(out))
    if fails or not ok:
        print("FAIL",fails); return 1
    print(f"OK sync {idx['product_count']} products {idx['available_count']} available index={size}B backup={b.name}")
    return 0
def cmd_check(args):
    fails,idx,size=validate(); ok,out=tests(args.device); lf,info=check_live()
    print("\n".join(out)); print("live",info)
    allf=fails+lf+([] if ok else ["tests failed"])
    if allf: print("FAIL",allf); return 1
    print(f"OK check {idx['product_count']}/{idx['available_count']} index={size}B")
    return 0
def cmd_publish(args):
    if cmd_sync(args): return 1
    files=PUBLISHABLE+data_files(); changed=[]
    for rel in files:
        src=ROOT/rel; dst=PUB/"website-prototype"/rel
        if not dst.exists() or sha(src)!=sha(dst):
            dst.parent.mkdir(parents=True,exist_ok=True); shutil.copy2(src,dst); changed.append("website-prototype/"+rel)
    if not changed: print("OK publish: nothing changed"); return check_live_report()
    manifest=pathlib.Path("/tmp/ks-website-manifest.bin")
    manifest.write_bytes(b"\0".join(p.encode() for p in changed)+b"\0")
    r=run(["/opt/hatch/bin/github","push-files","--owner","Kingdomofcyber1","--repo","Kings-shop","--branch","main",
           "--message",args.message,"--source-dir",str(PUB),"--paths-file",str(manifest)],timeout=300)
    print((r.stdout+r.stderr).strip()[-2000:])
    if r.returncode: print("FAIL publish push"); return 1
    STATE.write_text(json.dumps({"last_publish":time.strftime("%Y-%m-%dT%H:%M:%S%z"),"files":changed},indent=1))
    for i in range(12):
        time.sleep(10); fails,info=check_live()
        if not fails: print("OK publish live verified",info); return 0
    print("FAIL live verify after publish",fails,info); return 1
def check_live_report():
    fails,info=check_live(); print(info)
    if fails: print("FAIL",fails); return 1
    print("OK live"); return 0
def cmd_rollback(args):
    snaps=sorted(BACKUPS.iterdir()) if BACKUPS.exists() else []
    if not snaps: print("FAIL no backups"); return 1
    src=snaps[-1]; print("rolling back from",src.name)
    for p in src.rglob("*"):
        if p.is_file():
            t=ROOT/p.relative_to(src); t.parent.mkdir(parents=True,exist_ok=True); shutil.copy2(p,t)
    return cmd_publish(args)
if __name__=="__main__":
    ap=argparse.ArgumentParser(); ap.add_argument("cmd",choices=["sync","check","publish","rollback"])
    ap.add_argument("--device",action="store_true"); ap.add_argument("--message",default="Website maintenance: catalogue sync + checks")
    a=ap.parse_args()
    sys.exit({"sync":cmd_sync,"check":cmd_check,"publish":cmd_publish,"rollback":cmd_rollback}[a.cmd](a))
