#!/usr/bin/env python3
"""Queue exact local product images for Gemini gate in labelled sheets of 12.
Writes image-review/queue.json + sheets; never publishes. Parent/browser sends
each sheet to Gemini, records approved ids in product-image-allowlist.json,
then build_product_images.py + maintenance publish adds them lazily."""
import glob,json,os,pathlib
from PIL import Image,ImageDraw
ROOT=pathlib.Path(__file__).resolve().parent.parent;OUT=ROOT/'image-review';OUT.mkdir(exist_ok=True)
idx=json.loads((ROOT/'public/data/index.json').read_text());approved=json.loads((ROOT/'public/data/images.json').read_text()) if (ROOT/'public/data/images.json').exists() else {}
allow=json.loads((ROOT/'python/product-image-allowlist.json').read_text()) if (ROOT/'python/product-image-allowlist.json').exists() else {}
state=json.loads((ROOT/'image-review/review-state.json').read_text()) if (ROOT/'image-review/review-state.json').exists() else {}
excluded=set(allow)|set(state.get('held_for_fix',{}))|set(state.get('rejected',[]))
files={}
for f in glob.glob(str(pathlib.Path.home()/'workspace/king-s-shop-images/**/*'),recursive=True):
 if os.path.isfile(f) and pathlib.Path(f).suffix.lower() in {'.png','.jpg','.jpeg','.webp'}:files.setdefault(pathlib.Path(f).stem,f) if pathlib.Path(f).parent.name!='king-s-shop-images' else files.__setitem__(pathlib.Path(f).stem,f)
unsafe={'battlefield-6-ea-app','esim-giza-mobile-2gb-15d','google-ai-pro-1y-muse-ai-1b-bundle','google-play-gift-card-20-usd','google-play-gift-card-30-usd','google-play-gift-card-100-usd','google-veo-3-ultra-30d-bunnyflow','steam-gift-card-25-usd'}
rows=[{'id':p['id'],'name_en':p['name_en'],'price_egp':p['selling_price_egp'],'file':files[p['id']]} for p in idx['products'] if p['available'] and p['id'] in files and p['id'] not in approved and p['id'] not in excluded and p['id'] not in unsafe]
(OUT/'queue.json').write_text(json.dumps(rows,ensure_ascii=False,indent=1))
for s in range((len(rows)+11)//12):
 im=Image.new('RGB',(1200,1600),'white');d=ImageDraw.Draw(im)
 for i,p in enumerate(rows[s*12:(s+1)*12]):
  x=(i%3)*400;y=(i//3)*400;d.rectangle([x,y,x+399,y+399],outline='gray')
  try:
   a=Image.open(p['file']).convert('RGBA');a.thumbnail((380,330));bg=Image.new('RGB',a.size,'white');bg.paste(a,mask=a.getchannel('A'));im.paste(bg,(x+(400-a.width)//2,y+5))
  except Exception as e:d.text((x+10,y+100),str(e)[:60],fill='red')
  d.text((x+8,y+345),p['id'][:48],fill='black');d.text((x+8,y+365),p['name_en'][:48],fill='black')
 im.save(OUT/f'queue-{s+1:02d}.jpg',quality=88)
print(len(rows),'queued',(len(rows)+11)//12,'sheets')
