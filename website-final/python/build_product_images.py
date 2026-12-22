#!/usr/bin/env python3
"""Build lazy WebP product-image files + small manifest.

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
    return "data:image/webp;base64,"+base64.b64encode(path.read_bytes()).decode()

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

(ROOT / "public/data/images.json").write_text(json.dumps(manifest, ensure_ascii=False, sort_keys=True))
print(f"product images manifest: {len(manifest)} products")
