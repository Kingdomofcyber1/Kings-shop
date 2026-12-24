#!/usr/bin/env python3
"""Build Base64 WebP image chunks + small chunk manifest (text-only publish).

Sources, in order:
1. Existing Gemini-approved AR/EN poster data in public/data/images/*.json.
2. Optional reviewed allowlist python/product-image-allowlist.json mapping
   product id -> local exact-product image path. Only add an id after the
   Gemini image gate approves that exact file; never bulk-add local art.
"""
import base64, io, json, pathlib
from PIL import Image

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "public/images"
OUT.mkdir(parents=True, exist_ok=True)
for stale in OUT.glob("*.webp"):
    stale.unlink()
manifest = {}

def save(img, name):
    img = img.convert("RGBA")
    # Reject blank/near-uniform tiles so UI falls back to a letter mark.
    probe = img.copy(); probe.thumbnail((64, 64))
    colors = probe.convert("RGB").getcolors(4096)
    if colors and len(colors) <= 2:
        return None
    if not img.getchannel("A").getbbox():
        return None
    img.thumbnail((480, 480), Image.LANCZOS)
    bg = Image.new("RGB", img.size, (23, 26, 33))
    bg.paste(img, mask=img.getchannel("A"))
    path = OUT / name
    bg.save(path, "WEBP", quality=72, method=6)
    return "./images/"+name

# 1) Already-approved posters.
for f in sorted((ROOT / "public/data/images").glob("*.json")):
    for pid, pair in json.loads(f.read_text()).items():
        entry = {}
        for lang in ("ar", "en"):
            uri = pair.get(lang, "")
            if uri.startswith("data:image/") and "," in uri:
                raw = base64.b64decode(uri.split(",", 1)[1])
                url = save(Image.open(io.BytesIO(raw)), f"{pid}-{lang}.webp")
                if url: entry[lang] = url
        if entry:
            manifest[pid] = {"ar": entry.get("ar", entry.get("en")), "en": entry.get("en", entry.get("ar"))}

# 2) Gemini-approved exact local product images only.
allow = ROOT / "python/product-image-allowlist.json"
if allow.exists():
    for pid, src in json.loads(allow.read_text()).items():
        p = pathlib.Path(src).expanduser(); p = p if p.is_absolute() else ROOT / p
        if p.is_file():
            url = save(Image.open(p), f"{pid}.webp")
            if url: manifest[pid] = {"ar": url, "en": url}

# 3) Same exact game, Egypt-gift variant reuses approved base art.
import re
for pid in list(manifest):
    pass
idx=json.loads((ROOT/'public/data/index.json').read_text())
# Lifecycle: only products in the public payload may appear in the
# image manifest. Stopped/removed products leave payload, search,
# details AND images entirely (approved source art stays on disk for
# when a product returns, it just is not published).
_payload_ids={p['id'] for p in idx['products']}
manifest={pid:v for pid,v in manifest.items() if pid in _payload_ids}
for prod in idx['products']:
    pid=prod['id']
    if pid in manifest: continue
    for base in (re.sub(r'-steam-eg$','-steam',pid),re.sub(r'-steam-eg$','',pid)):
        if base in manifest:
            manifest[pid]=manifest[base]; break

# Text-only publish route: GitHub push-files connector accepts UTF-8
# text only, so binary images/*.webp can never be pushed through it.
# Publish Base64 WebP data URIs in data/images-NN.json chunks instead;
# App.tsx fetches chunks in parallel and merges each as it arrives.
# WebP files stay local build artifacts only (never in publish set).
for old in (ROOT / "public/data").glob("images-*.json"):
    old.unlink()
compact = {}
for pid in sorted(manifest):
    entry = manifest[pid]
    compact[pid] = {"ar": entry["ar"]} if entry.get("ar") == entry.get("en") else entry
referenced = {url.rsplit("/", 1)[-1] for entry in compact.values() for url in entry.values()}
for orphan in OUT.glob("*.webp"):
    if orphan.name not in referenced:
        orphan.unlink()
def data_uri(url):
    raw = (OUT / url.rsplit("/", 1)[-1]).read_bytes()
    return "data:image/webp;base64," + base64.b64encode(raw).decode()
chunks, cur, cur_size = [], {}, 2
for pid in sorted(compact):
    entry = {lang: data_uri(url) for lang, url in compact[pid].items()}
    size = len(json.dumps({pid: entry}, separators=(",", ":"))) + 1
    if cur and cur_size + size > 750000:
        chunks.append(cur); cur, cur_size = {}, 2
    cur[pid] = entry; cur_size += size
if cur:
    chunks.append(cur)
chunk_names = []
# product id -> chunk position, so the browser fetches only the
# chunks containing visible products instead of all ~10MB at once.
chunk_index = {}
for i, chunk in enumerate(chunks):
    name = f"images-{i + 1:02d}.json"; chunk_names.append(name)
    for pid in chunk:
        chunk_index[pid] = i
    (ROOT / "public/data" / name).write_text(
        json.dumps(chunk, ensure_ascii=False, sort_keys=True, separators=(",", ":")))
manifest_path = ROOT / "public/data/images.json"
manifest_path.write_text(json.dumps(
    {"count": len(compact), "chunks": chunk_names, "index": chunk_index},
    ensure_ascii=False, sort_keys=True, separators=(",", ":")))
files = list(OUT.glob("*.webp"))
print(f"product images manifest: {len(compact)} products, {len(chunk_names)} base64 chunks, "
      f"{sum((ROOT/'public/data'/n).stat().st_size for n in chunk_names)} chunk bytes, "
      f"{len(files)} local-only webp files, {manifest_path.stat().st_size} manifest bytes")
