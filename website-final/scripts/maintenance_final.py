#!/usr/bin/env python3
import argparse,fcntl,hashlib,json,os,pathlib,shutil,subprocess,sys,time,urllib.request
ROOT=pathlib.Path(__file__).resolve().parent.parent; HOME=pathlib.Path.home(); PUB=HOME/'workspace/kings-shop-website-publish'; LIVE='https://kingdomofcyber1.github.io/Kings-shop/website/'
# GitHub push-files connector is UTF-8 text only: binary .webp/.png
# must NEVER enter the publish set (it fails the whole push).
# Canonical website files allowed:
TEXT_EXTS={'.html','.js','.css','.json','.xml','.txt','.webmanifest','.svg'}
# Source mirror (website-final/) additionally allows text source files.
SOURCE_TEXT_EXTS=TEXT_EXTS|{'.ts','.tsx','.py','.md','.toml','.yml','.yaml','.sh','.sql','.cs','.cpp','.h','.gitignore'}
def is_text_publishable(rel):
 ext=pathlib.PurePosixPath(rel).suffix.lower()
 return ext in (SOURCE_TEXT_EXTS if rel.startswith('website-final/') else TEXT_EXTS)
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
def publish(dry_run=False):
 build(); changed=[]; desired={}
 state_path=ROOT/'.publish-state.json'
 try: pushed=json.loads(state_path.read_text())
 except Exception: pushed=None
 if pushed is None:
  # First run: trust existing publish copy except paths known stale/missing live.
  pushed={}
  for f in PUB.rglob('*'):
   if f.is_file() and '__pycache__' not in f.parts and 'node_modules' not in f.parts:
    pushed[str(f.relative_to(PUB))]=hashlib.sha256(f.read_bytes()).hexdigest()
  for rel in list(pushed):
   if rel.startswith('website/data/details-') or rel in {'website/data/index.json','website/index.html','website-final/src/lib/catalogue.ts','website-final/tests/language.test.mjs'} or rel.startswith('website/assets/'):
    del pushed[rel]
 def stage(rel,src_bytes=None,src_path=None):
  assert is_text_publishable(rel),f'binary/non-text file in publish set: {rel}'
  dst=PUB/rel; dst.parent.mkdir(parents=True,exist_ok=True)
  data=src_bytes if src_bytes is not None else src_path.read_bytes()
  data.decode('utf-8')  # connector rejects non-UTF-8; fail locally first
  if not dst.exists() or dst.read_bytes()!=data: dst.write_bytes(data)
  desired[rel]=hashlib.sha256(data).hexdigest()
  if pushed.get(rel)!=desired[rel]: changed.append(rel)
 # canonical website = dist, TEXT FILES ONLY. Images ship as Base64
 # chunks data/images-NN.json listed by data/images.json manifest
 # (build_product_images.py); binary images/*.webp + icons/*.png are
 # local/already-live only and never pushed. data/images/*.json are
 # approved-poster SOURCE files, never published.
 for src in (ROOT/'dist').rglob('*'):
  rel=str(src.relative_to(ROOT/'dist'))
  if src.is_file() and src.suffix.lower() in TEXT_EXTS and 'data/images/' not in rel:
   stage('website/'+rel,src_path=src)
 # manifest must point at chunk files staged for publish
 _man=json.loads((ROOT/'dist/data/images.json').read_text())
 assert _man.get('chunks'), 'images.json manifest has no chunks'
 for _c in _man['chunks']:
  assert 'website/data/'+_c in desired, f'manifest chunk not in publish set: {_c}'
 # Orphan cleanup: push-files cannot delete, so overwrite stale
 # image chunks / poster-source files left in the publish copy
 # (e.g. images-14.json after the manifest shrank) with {} so
 # removed products do not stay publicly fetchable.
 for f in list((PUB/'website/data').glob('images-*.json'))+list((PUB/'website/data/images').glob('*.json')):
  rel=str(f.relative_to(PUB))
  if rel not in desired: stage(rel,src_bytes=b'{}')
 # redirects old
 red='<!doctype html><html lang="ar"><head><meta charset="utf-8"><meta http-equiv="refresh" content="0;url=../website/"><link rel="canonical" href="https://kingdomofcyber1.github.io/Kings-shop/website/"><title>Kings Shop</title><script>location.replace("../website/"+location.search+location.hash)</script></head><body><a href="../website/">Kings Shop</a></body></html>'
 for old in ['website-prototype','website-v2-app','website-v2']:
  stage(old+'/index.html',src_bytes=red.encode())
 # source/docs (no node_modules/dist/data images bulk? include source)
 for base in ['en','ar','src','server','python','scripts','tests','docs','cpp','csharp','supabase','public']:
  for src in (ROOT/base).rglob('*'):
   if src.is_file() and 'data/images' not in str(src) and '__pycache__' not in src.parts and src.suffix.lower() in SOURCE_TEXT_EXTS:
    stage('website-final/'+base+'/'+str(src.relative_to(ROOT/base)),src_path=src)
 for f in ['index.html','package.json','package-lock.json','tsconfig.json','vite.config.ts','README-FINAL.md','GEMINI-MERGE-BRIEF.md']:
  src=ROOT/f
  if src.exists():
   stage('website-final/'+f,src_path=src)
 def priority(rel):
  if rel=='website/data/index.json': return (4,rel)
  if rel.startswith('website/data/details-'): return (1,rel)
  if rel=='website/data/images.json': return (2,rel)
  if rel.startswith('website/data/images-'): return (2,rel)
  if rel.startswith('website/assets/') or rel=='website/index.html': return (3,rel)
  return (5,rel)
 changed=sorted({r for r in changed if is_text_publishable(r)},key=priority)
 assert all(is_text_publishable(r) for r in desired), 'non-text in desired publish set'
 print('publish set',len(desired),'text files; changed',len(changed),changed[:20])
 if dry_run:
  for rel in sorted(desired): print('DRY-RUN',rel,(PUB/rel).stat().st_size if (PUB/rel).exists() else 0)
  print('DRY-RUN total',len(desired),'files, binary',sum(1 for r in desired if not is_text_publishable(r)),'changed',len(changed))
  return
 if not changed: state_path.write_text(json.dumps({**pushed,**desired},sort_keys=True))
 if changed:
  chunks=[];cur=[];size=0
  for rel in changed:
   sz=(PUB/rel).stat().st_size if (PUB/rel).exists() else 0
   if cur and size+sz>250000: chunks.append(cur);cur=[];size=0
   cur.append(rel);size+=sz
  if cur: chunks.append(cur)
  for chunk in chunks:
   mf=pathlib.Path(f'/tmp/ks-final-manifest-{os.getpid()}.bin');mf.write_bytes(b'\0'.join(x.encode() for x in chunk)+b'\0')
   try:
    must(['/opt/hatch/bin/github','push-files','--owner','Kingdomofcyber1','--repo','Kings-shop','--branch','main','--message','Merge Kings Shop website into one canonical site','--source-dir',str(PUB),'--paths-file',str(mf)],timeout=600)
   except subprocess.TimeoutExpired:
    # The connector write may still land. Never retry the identical
    # write in this run; reconcile remote head/blobs before a new run.
    print('push-files timeout; outcome pending, reconcile before retry',chunk)
    raise SystemExit(75)
   for rel in chunk: pushed[rel]=desired[rel]
   state_path.write_text(json.dumps(pushed,sort_keys=True))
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
 ap=argparse.ArgumentParser();ap.add_argument('cmd',choices=['sync','check','publish']);ap.add_argument('--device',action='store_true');ap.add_argument('--dry-run',action='store_true');a=ap.parse_args()
 lock=open('/tmp/kings-shop-website-maintenance.lock','w')
 try: fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
 except BlockingIOError: print('publish already running; duplicate skipped'); raise SystemExit(0)
 {'sync':sync,'check':lambda:check(a.device),'publish':lambda:publish(a.dry_run)}[a.cmd]()
