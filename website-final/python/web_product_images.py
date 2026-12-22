#!/usr/bin/env python3
"""Fast web-sourced official product-image pipeline for Kings Shop website.

Why: local 12-tile review cards were too slow. This pipeline instead:
1. Groups catalogue variants that share the same game/brand artwork.
2. Searches the web for official cover art / logos (image-search CLI).
3. Rejects marketplaces, resellers and supplier-looking hosts outright.
4. Downloads only the best official-looking candidate, validates image bytes,
   dimensions, hash and OCR leak terms (supplier/cost/price/credentials).
5. Records source page, media URL, host and rights note for every asset.
6. Emits large Gemini review sheets (48 assets/sheet, ID only, no prices).
7. Publishes nothing by itself: `apply` only adds IDs listed in an approvals
   file produced after Gemini review, then the normal build/publish runs.

Rights note: publisher/brand artwork is recorded as nominative product
identification only; no open licence is claimed unless the source says so.
"""
import argparse, concurrent.futures, hashlib, json, pathlib, re, shutil, subprocess, sys, unicodedata
from urllib.parse import urlparse
from PIL import Image, ImageDraw

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "image-review" / "web"
ASSETS = OUT / "assets"
REGISTRY = OUT / "registry.json"
ALLOWLIST = ROOT / "python" / "product-image-allowlist.json"

# Hosts that are official stores / publisher or brand CDNs (preferred).
OFFICIAL_HOST_HINTS = (
    "steamstatic.com", "steampowered.com", "playstation.com", "nintendo.",
    "xbox.com", "microsoft.com", "apple.com", "mzstatic.com", "google.com",
    "gstatic.com", "googleusercontent.com", "adobe.com", "canva.com",
    "capcut.com", "openai.com", "anthropic.com", "claude.ai", "ea.com",
    "ubisoft.com", "epicgames.com", "gog.com", "battlenet.com", "blizzard.com",
    "riotgames.com", "roblox.com", "minecraft.net", "spotify.com",
    "netflix.com", "amazon.com", "media-amazon.com", "wikipedia.org",
    "wikimedia.org", "githubusercontent.com", "telegram.org", "discord.com",
    "zoom.us", "notion.so", "figma.com", "autodesk.com", "ccleaner.com",
    "avast.com", "bitdefender.com", "nordvpn.com", "expressvpn.com",
    "cyberghostvpn.com", "surfshark.com", "proton.me", "duolingo.com",
    "grammarly.com", "coursera.org", "udemy.com", "linkedin.com",
    "meta.com", "facebook.com", "instagram.com", "tiktok.com", "youtube.com",
    "ytimg.com", "twitch.tv", "paypal.com", "visa.com", "mastercard.com",
    "binance.com", "pubgmobile.com", "garena.com", "hoyoverse.com",
    "mihoyo.com", "ea.com", "2k.com", "rockstargames.com", "bethesda.net",
    "square-enix-games.com", "bandainamcoent.com", "sega.com", "capcom.com",
    "s-microsoft.com", "xboxwire", "thesourcemediaassets.com", "mojang.com",
    "elevenlabs.io", "ccleaner.com", "gendigital.com", "moonton.com",
    "hogwartslegacy.com", "warnerbros.com", "minecraft.net", "zoom.us",
    "akamai.steamstatic.com", "cdn.akamai.steamstatic.com", "steamcdn",
    "epicgames.com", "unrealengine.com", "playstation.net", "sony.com",
    "konami.com", "warnerbrosgames.com", "cdprojektred.com", "larian.com",
)
# Never source product art from a marketplace / reseller / supplier surface.
BLOCKED_HOST_HINTS = (
    "digiseller", "plati.", "g2g.com", "eneba", "kinguin", "g2a.com",
    "gamivo", "loaded.com", "driffle", "funpay", "z2u", "playerauctions",
    "ebay.", "aliexpress", "alibaba", "etsy.", "pinterest", "reddit",
    "fbcdn.net", "cdninstagram", "twimg.com", "gamesdrop", "boardrussia",
    "appagg", "gg.deals", "isthereanydeal", "cheapshark", "allkeyshop",
    "keysforgames", "royalcdkeys", "cdkeys", "instant-gaming", "mmoga",
    "keysalley", "hepsiburada", "sadesign", "blogger.googleusercontent",
    "paymenter", "k4g.com", "topuplist",
    "seagm", "gamsgo", "kryptomate", "hivekey", "sobe", "nexora",
)
LEAK_RE = re.compile(
    r"(supplier|buy[_ ]?from|cost[_ ]?usd|wholesale|reseller|password|"
    r"credential|login details|account details|\bEGP\b|جنيه|"
    r"\$\s?\d|\d+\s?(USD|EGP|EUR)\b)", re.I)

VARIANT_WORDS = {
    "steam", "gog", "uplay", "ubisoft", "connect", "ps5", "ps4", "psn",
    "xbox", "global", "egypt", "gift", "key", "account", "purchase",
    "subscription", "month", "months", "year", "years", "day", "days",
    "full", "warranty", "no", "invite", "slot", "slots", "device",
    "devices", "official", "personal", "private", "shared", "admin",
    "member", "members", "add", "link", "code", "redeem", "activation",
    "keyglobal", "pc", "windows", "mac", "android", "ios", "online",
    "service", "services", "plan", "access", "license", "licence",
    "digital", "download", "version", "editionkey", "region", "free",
    "new", "user", "users", "fw", "nw", "vip", "best", "seller",
}
# Keep denomination-bearing products distinct: printed value must match.
VALUE_CATEGORIES = {"Gift Cards", "Visa", "eSIM"}


def slugify(text):
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:80] or "asset"


def clean_title(name):
    s = re.sub(r"[🇪🇬🇺🇸🇦🇪🌍✂️👑]", " ", name)
    s = re.split(r"\s[—–-]\s|\||\(", s)[0]
    return " ".join(s.split())


def canonical_key(p):
    title = clean_title(p["name_en"]).lower()
    title = re.sub(r"[^a-z0-9 ]", " ", title)
    words = []
    for w in title.split():
        if w in VARIANT_WORDS:
            continue
        if re.fullmatch(r"\d+(m|y|d|mo|yr)", w):
            continue
        if p["category"] not in VALUE_CATEGORIES and re.fullmatch(r"\d+(gb|tb|credits?|tokens?)", w):
            continue
        words.append(w)
    key = " ".join(words[:8]).strip()
    return key or slugify(p["name_en"])


def query_for(p, key):
    title = clean_title(p["name_en"])
    if p["category"] == "Games":
        return f"{title} official cover art"
    if p["category"] in VALUE_CATEGORIES:
        return f"{title} official card"
    return f"{title} official logo"


def load_products():
    idx = json.loads((ROOT / "public/data/index.json").read_text())
    imgs = json.loads((ROOT / "public/data/images.json").read_text())
    return idx["products"], imgs


def plan(limit=None, category=None):
    products, imgs = load_products()
    groups = {}
    for p in products:
        if not p["available"] or p["id"] in imgs:
            continue
        if category and p["category"] != category:
            continue
        key = canonical_key(p)
        g = groups.setdefault(key, {"key": key, "slug": slugify(key),
                                     "category": p["category"], "ids": [],
                                     "names": [], "query": query_for(p, key)})
        g["ids"].append(p["id"]); g["names"].append(p["name_en"])
    rows = sorted(groups.values(), key=lambda g: (-len(g["ids"]), g["slug"]))
    return rows[:limit] if limit else rows


def host_of(url):
    try:
        return (urlparse(url).hostname or "").lower()
    except Exception:
        return ""


def score_candidate(group, r):
    media = r.get("media_url") or ""
    page = r.get("page_url") or ""
    if not media.startswith("https://"):
        return -999
    mh, ph = host_of(media), host_of(page)
    if any(b in mh or b in ph for b in BLOCKED_HOST_HINTS):
        return -999
    desc = (r.get("description") or "") + " " + (r.get("title") or "")
    if LEAK_RE.search(desc):
        return -500
    score = 0
    if any(h in mh for h in OFFICIAL_HOST_HINTS):
        score += 100
    if any(h in ph for h in OFFICIAL_HOST_HINTS):
        score += 60
    # Title-token overlap with the canonical key.
    tokens = [t for t in group["key"].split() if len(t) > 2]
    low = desc.lower()
    score += 8 * sum(1 for t in tokens if t in low)
    if "official" in low or "cover art" in low or "logo" in low:
        score += 10
    if "?" in media:
        score -= 5
    return score


def search(group):
    queries = [group["query"]]
    title = clean_title(group["names"][0]) if group.get("names") else group["key"]
    if group["category"] == "Games":
        queries.append(f"{title} official key art")
    elif group["category"] in VALUE_CATEGORIES:
        queries.append(f"{title} official product image")
    else:
        queries.append(f"{title} logo official site")
    best, best_score = None, -999
    for q in queries:
        try:
            out = subprocess.run(
                ["/opt/hatch/bin/image-search", q, "--max-results", "8"],
                capture_output=True, text=True, timeout=60)
            data = json.loads(out.stdout)
        except Exception:
            continue
        for r in data.get("results", []):
            sc = score_candidate(group, r)
            if sc > best_score:
                best, best_score = r, sc
        if best_score >= 100:
            break
    if best is None or best_score < 16:
        return group, None, f"no official-looking candidate (best score {best_score})"
    best = dict(best); best["_score"] = best_score
    return group, best, None


def download(url, dest):
    # Skill preflight: cross-origin referer, bounded timeouts, image accept.
    try:
        head = subprocess.run(
            ["curl", "-fsSLI", "-A", "Mozilla/5.0",
             "-H", "Accept: image/png,image/jpeg,image/gif,image/webp,image/*;q=0.5",
             "-H", "Referer: https://example.com/", url],
            capture_output=True, text=True, timeout=30)
    except subprocess.TimeoutExpired:
        return "preflight timeout"
    if head.returncode != 0:
        return f"preflight failed rc={head.returncode}"
    ctype = ""
    for line in head.stdout.splitlines():
        if line.lower().startswith("content-type:"):
            ctype = line.split(":", 1)[1].strip().lower()
    if ctype and not ctype.startswith("image/"):
        return f"non-image content-type {ctype}"
    try:
        got = subprocess.run(
            ["curl", "-fsSL", "--connect-timeout", "10", "--max-time", "45",
             "-A", "Mozilla/5.0",
             "-H", "Accept: image/png,image/jpeg,image/gif,image/webp,image/*;q=0.5",
             "-o", str(dest), url],
            capture_output=True, text=True, timeout=60)
    except subprocess.TimeoutExpired:
        return "download timeout"
    if got.returncode != 0:
        return f"download failed rc={got.returncode}"
    return None


def ocr_text(path):
    if not shutil.which("tesseract"):
        return ""
    try:
        r = subprocess.run(["tesseract", str(path), "stdout", "--psm", "11"],
                           capture_output=True, text=True, timeout=60)
        return r.stdout or ""
    except Exception:
        return ""


def process_candidate(item):
    group, cand, err = item
    entry = {"key": group["key"], "category": group["category"],
             "ids": group["ids"], "names": group["names"],
             "query": group["query"], "status": "held", "reason": err}
    if not cand:
        return group["slug"], entry
    ext = pathlib.Path(urlparse(cand["media_url"]).path).suffix.lower()
    if ext not in {".png", ".jpg", ".jpeg", ".webp", ".gif"}:
        ext = ".img"
    dest = ASSETS / f"{group['slug']}{ext}"
    derr = None if dest.is_file() and dest.stat().st_size > 1000 else download(cand["media_url"], dest)
    if derr:
        entry["reason"] = derr
        return group["slug"], entry
    try:
        with Image.open(dest) as im:
            im.verify()
        with Image.open(dest) as im:
            w, h, fmt = im.width, im.height, im.format
        if min(w, h) < 120:
            entry["reason"] = f"too small {w}x{h}"
        else:
            text = ocr_text(dest)
            leak = LEAK_RE.search(text)
            entry.update({
                "status": "held" if leak else "ready_for_gemini",
                "reason": f"OCR leak term: {leak.group(0)}" if leak else None,
                "file": str(dest.relative_to(ROOT)),
                "media_url": cand["media_url"],
                "page_url": cand.get("page_url"),
                "media_host": host_of(cand["media_url"]),
                "score": cand["_score"], "width": w, "height": h,
                "format": fmt,
                "sha256": hashlib.sha256(dest.read_bytes()).hexdigest(),
                "rights": "Publisher/brand artwork from official-looking "
                          "source; nominative product identification only, "
                          "no open licence claimed.",
                "ocr_excerpt": " ".join(text.split())[:240],
            })
    except Exception as e:
        entry["reason"] = f"invalid image: {e}"
    return group["slug"], entry


def fetch_batch(limit, category, workers, retry_held=False):
    OUT.mkdir(parents=True, exist_ok=True); ASSETS.mkdir(parents=True, exist_ok=True)
    registry = json.loads(REGISTRY.read_text()) if REGISTRY.exists() else {}
    if retry_held:
        registry = {k: v for k, v in registry.items() if v["status"] != "held"}
    groups = [g for g in plan(category=category) if g["slug"] not in registry]
    groups = groups[:limit]
    print(f"fetching {len(groups)} canonical assets "
          f"covering {sum(len(g['ids']) for g in groups)} product ids", flush=True)
    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as ex:
        results = list(ex.map(search, groups))
    ok = held = 0
    # Download + OCR in parallel too; checkpoint registry after every asset so
    # an interrupted run never loses completed work.
    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as ex:
        for slug, entry in ex.map(process_candidate, results):
            registry[slug] = entry
            ok += entry["status"] == "ready_for_gemini"
            held += entry["status"] != "ready_for_gemini"
            REGISTRY.write_text(json.dumps(registry, ensure_ascii=False, indent=1, sort_keys=True))
            print(slug, entry["status"], entry.get("reason") or "", flush=True)
    print(f"ready_for_gemini={ok} held={held} registry={len(registry)}")
    return registry


def sheets(per_sheet=48):
    registry = json.loads(REGISTRY.read_text()) if REGISTRY.exists() else {}
    ready = [e for e in registry.values() if e["status"] == "ready_for_gemini"]
    ready.sort(key=lambda e: e["file"])
    cols, cell_w, cell_h = 6, 300, 300
    made = []
    for s in range((len(ready) + per_sheet - 1) // per_sheet):
        batch = ready[s * per_sheet:(s + 1) * per_sheet]
        rows = (len(batch) + cols - 1) // cols
        im = Image.new("RGB", (cols * cell_w, rows * cell_h), "white")
        d = ImageDraw.Draw(im)
        for i, e in enumerate(batch):
            x, y = (i % cols) * cell_w, (i // cols) * cell_h
            d.rectangle([x, y, x + cell_w - 1, y + cell_h - 1], outline="gray")
            try:
                a = Image.open(ROOT / e["file"]).convert("RGBA")
                a.thumbnail((cell_w - 16, cell_h - 64))
                bg = Image.new("RGB", a.size, (23, 26, 33))
                bg.paste(a, mask=a.getchannel("A"))
                im.paste(bg, (x + (cell_w - a.width) // 2, y + 6))
            except Exception as ex:
                d.text((x + 8, y + 60), str(ex)[:40], fill="red")
            d.text((x + 8, y + cell_h - 52), e["ids"][0][:44], fill="black")
            d.text((x + 8, y + cell_h - 34),
                   f"+{len(e['ids']) - 1} variants" if len(e["ids"]) > 1 else "single",
                   fill="black")
            d.text((x + 8, y + cell_h - 16), e["media_host"][:44], fill="black")
        path = OUT / f"gemini-sheet-{s + 1:02d}.jpg"
        im.save(path, quality=88); made.append(str(path))
        (OUT / f"gemini-sheet-{s + 1:02d}.json").write_text(
            json.dumps([{"slug": e["file"], "ids": e["ids"]} for e in batch],
                       ensure_ascii=False, indent=1))
    print(f"sheets={len(made)} assets={len(ready)} "
          f"ids={sum(len(e['ids']) for e in ready)}")
    for m in made:
        print(m)


def apply_approvals(path):
    """approvals file: {"approved_slugs": [...], "rejected_slugs": [...]}"""
    registry = json.loads(REGISTRY.read_text())
    approvals = json.loads(pathlib.Path(path).read_text())
    allow = json.loads(ALLOWLIST.read_text()) if ALLOWLIST.exists() else {}
    added = 0
    for slug in approvals.get("approved_slugs", []):
        e = registry.get(slug)
        if not e or e["status"] != "ready_for_gemini":
            print(f"skip {slug}: not ready"); continue
        for pid in e["ids"]:
            if pid not in allow:
                allow[pid] = str(ROOT / e["file"]); added += 1
        e["status"] = "approved"
    for slug in approvals.get("rejected_slugs", []):
        if slug in registry:
            registry[slug]["status"] = "rejected"
    ALLOWLIST.write_text(json.dumps(allow, ensure_ascii=False, indent=1, sort_keys=True))
    REGISTRY.write_text(json.dumps(registry, ensure_ascii=False, indent=1, sort_keys=True))
    print(f"allowlist ids added={added} total={len(allow)}; "
          "now run build_product_images.py + maintenance_final.py publish")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["plan", "fetch", "sheets", "apply", "stats"])
    ap.add_argument("--limit", type=int, default=96)
    ap.add_argument("--category")
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--approvals")
    ap.add_argument("--retry-held", action="store_true")
    a = ap.parse_args()
    if a.cmd == "plan":
        rows = plan(a.limit, a.category)
        print(f"canonical groups={len(rows)} ids={sum(len(g['ids']) for g in rows)}")
        for g in rows:
            print(len(g["ids"]), g["category"], g["slug"], "|", g["query"])
    elif a.cmd == "fetch":
        fetch_batch(a.limit, a.category, a.workers, a.retry_held)
    elif a.cmd == "sheets":
        sheets()
    elif a.cmd == "apply":
        apply_approvals(a.approvals)
    elif a.cmd == "stats":
        products, imgs = load_products()
        av = [p for p in products if p["available"]]
        miss = [p for p in av if p["id"] not in imgs]
        groups = plan()
        registry = json.loads(REGISTRY.read_text()) if REGISTRY.exists() else {}
        print(f"available={len(av)} with_image={len(av) - len(miss)} "
              f"placeholder={len(miss)} canonical_groups={len(groups)} "
              f"registry={len(registry)} "
              f"ready={sum(e['status'] == 'ready_for_gemini' for e in registry.values())} "
              f"held={sum(e['status'] == 'held' for e in registry.values())}")


if __name__ == "__main__":
    main()
