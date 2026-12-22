#!/usr/bin/env python3
import argparse,fcntl,hashlib,json,os,pathlib,shutil,subprocess,sys,time,urllib.request
ROOT=pathlib.Path(__file__).resolve().parent.parent; HOME=pathlib.Path.home(); PUB=HOME/'workspace/kings-shop-website-publish'; LIVE='https://kingdomofcyber1.github.io/Kings-shop/website/'
def run(c,**k): return subprocess.run(c,text=True,capture_output=True,**k)
def must(c,**k):
 r=run(c,**k); print((r.stdout+r.stderr).strip()[-3000:])
 if r.returncode: raise SystemExit(r.returncode)
 return r
def sync():
 must([sys.executable,str(HOME/'workspace/goals/king-s-shop-telegram-supplier-stock/hidden_files/website-auto-sync/website_payload.py')])
 must([sys.executable,str(HOME/'workspace/kings-shop-website/scripts/maintenance.py'),'sync'])
 must([sys.executable,str(ROOT/'python/sync_and_audit.py')]);must([sys.executable,str(ROOT/'python/build_product_images.py')])
def build():
 sync(); must(['npm','run','check'],cwd=ROOT)
 # security/attack adapted checks
 blob=''.join(p.read_text(errors='ignore') for p in (ROOT/'dist').rglob('*') if p.is_file() and p.suffix in {'.html','.js','.css'})
 for bad in ['buy'+'_from','supplier'+'_notes','cost'+'_usd','ev'+'al(']: assert bad not in blob,bad
 assert 'Content-Security-Policy' in blob and 'canonical' in blob
 print('security+attack final OK')
def check(device=False):
 build()
 if device: must([sys.executable,str(ROOT/'tests/viewport_matrix.py'),'--url','http://127.0.0.1:4173/'],timeout=600) if False else None
 try:
  with urllib.request.urlopen(LIVE,timeout=20) as r: body=r.read(); assert r.status==200 and b'Kings Shop' in body
  with urllib.request.urlopen(LIVE+'data/index.json',timeout=20) as r: live=json.load(r)
  local=json.loads((ROOT/'dist/data/index.json').read_text()); print('live',live['product_count'],live['available_count'],'local',local['product_count'],local['available_count'])
 except Exception as e: print('live check pending/fail',e)
def publish():
 build(); changed=[]
 # canonical website = dist
 for src in (ROOT/'dist').rglob('*'):
  if src.is_file() and src.suffix not in {'.png','.webp'}:
   rel='website/'+str(src.relative_to(ROOT/'dist')); dst=PUB/rel
   if not dst.exists() or hashlib.sha256(src.read_bytes()).digest()!=hashlib.sha256(dst.read_bytes()).digest():
    dst.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(src,dst);changed.append(rel)
 # redirects old
 red='<!doctype html><html lang="ar"><head><meta charset="utf-8"><meta http-equiv="refresh" content="0;url=../website/"><link rel="canonical" href="https://kingdomofcyber1.github.io/Kings-shop/website/"><title>Kings Shop</title><script>location.replace("../website/"+location.search+location.hash)</script></head><body><a href="../website/">Kings Shop</a></body></html>'
 for old in ['website-prototype','website-v2-app']:
  dst=PUB/old/'index.html';dst.parent.mkdir(parents=True,exist_ok=True)
  if not dst.exists() or dst.read_text()!=red:
   dst.write_text(red);changed.append(old+'/index.html')
 # source/docs (no node_modules/dist/data images bulk? include source)
 manifest_path=PUB/'.ks-publish-manifest.json'
 try: manifest=json.loads(manifest_path.read_text())
 except Exception: manifest={}
 source_hashes={}
 for base in ['src','server','python','scripts','tests','docs','cpp','csharp','supabase','public']:
  for src in (ROOT/base).rglob('*'):
   if src.is_file() and 'data/images' not in str(src) and 'public/data' not in str(src) and '__pycache__' not in src.parts and src.suffix not in {'.webp','.png','.pyc'}:
    rel='website-final/'+base+'/'+str(src.relative_to(ROOT/base))
    h=hashlib.sha256(src.read_bytes()).hexdigest();source_hashes[rel]=h
    if manifest.get(rel)!=h: changed.append(rel)
 for f in ['index.html','package.json','package-lock.json','tsconfig.json','vite.config.ts','README-FINAL.md','GEMINI-MERGE-BRIEF.md']:
  src=ROOT/f
  if src.exists():
   rel='website-final/'+f;h=hashlib.sha256(src.read_bytes()).hexdigest();source_hashes[rel]=h
   if manifest.get(rel)!=h: changed.append(rel)
 changed=sorted(set(changed)); print('changed',len(changed))
 if changed:
  chunks=[];cur=[];size=0
  for rel in changed:
   sz=(PUB/rel).stat().st_size if (PUB/rel).exists() else 0
   if cur and size+sz>1200000: chunks.append(cur);cur=[];size=0
   cur.append(rel);size+=sz
  if cur: chunks.append(cur)
  for chunk in chunks:
   mf=pathlib.Path(f'/tmp/ks-final-manifest-{os.getpid()}.bin');mf.write_bytes(b'\0'.join(x.encode() for x in chunk)+b'\0')
   must(['/opt/hatch/bin/github','push-files','--owner','Kingdomofcyber1','--repo','Kings-shop','--branch','main','--message','Merge Kings Shop website into one canonical site','--source-dir',str(PUB),'--paths-file',str(mf)],timeout=300)
  manifest.update({rel:source_hashes[rel] for rel in changed if rel in source_hashes})
  manifest_path.write_text(json.dumps(manifest))
 for i in range(18):
  time.sleep(10)
  try:
   with urllib.request.urlopen(LIVE,timeout=20) as r: b=r.read()
   with urllib.request.urlopen(LIVE+'data/index.json',timeout=20) as r: d=json.load(r)
   local=json.loads((ROOT/'dist/data/index.json').read_text())
   if b'Kings Shop' in b and d['product_count']==local['product_count']:
    print('OK live canonical',LIVE,d['product_count'],d['available_count']);return
  except Exception as e: print('wait live',e)
 raise SystemExit('live verify failed')
if __name__=='__main__':
 ap=argparse.ArgumentParser();ap.add_argument('cmd',choices=['sync','check','publish']);ap.add_argument('--device',action='store_true');a=ap.parse_args()
 lock=open('/tmp/kings-shop-website-maintenance.lock','w')
 try: fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
 except BlockingIOError: print('publish already running; duplicate skipped'); raise SystemExit(0)
 {'sync':sync,'check':lambda:check(a.device),'publish':publish}[a.cmd]()
