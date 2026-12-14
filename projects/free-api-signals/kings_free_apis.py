#!/usr/bin/env python3
"""Safe, keyless free-API helpers for Kings Shop internal work.

Design rules (audited 2026-12-14 against public-apis + provider terms):
- No API keys, no signup, no purchases.
- Every call is cached on disk with a conservative TTL; a single attempt is
  made per cache miss (no retry storms). HTTP 429 is surfaced, not retried.
- Never send customer private data: email checks send the DOMAIN only,
  IP lookup requires explicit consent flag and returns country only,
  translation requires an explicit public-text flag, QR/screenshot inputs
  must be public URLs without credentials.
- Market figures are signals only. They never replace Ali's fixed working
  rate (57 EGP/USD) or a verified supplier cost.
- Attribution metadata travels with every result; keep it when publishing.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import date, datetime, timezone
from pathlib import Path

USER_AGENT = "KingsShop-FreeAPI-Audit/1.0 (internal tooling; cached, low volume)"
CACHE_DIR = Path(os.environ.get(
    "KINGS_FREE_API_CACHE",
    Path(__file__).resolve().parent / "cache",
))
TIMEOUT = 20


class FreeAPIError(RuntimeError):
    pass


def _cache_path(key: str) -> Path:
    digest = hashlib.sha256(key.encode()).hexdigest()[:32]
    return CACHE_DIR / f"{digest}.json"


def _read_cache(key: str, ttl: int):
    path = _cache_path(key)
    try:
        blob = json.loads(path.read_text())
    except (OSError, ValueError):
        return None
    if time.time() - blob.get("fetched_at_epoch", 0) <= ttl:
        blob["from_cache"] = True
        return blob
    return None


def _write_cache(key: str, blob: dict) -> None:
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    path = _cache_path(key)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(blob, ensure_ascii=False))
    tmp.replace(path)


def _fetch_json(url: str, *, provider: str, attribution: str, ttl: int,
                cache_key: str | None = None) -> dict:
    key = cache_key or url
    hit = _read_cache(key, ttl)
    if hit is not None:
        return hit
    req = urllib.request.Request(url, headers={
        "User-Agent": USER_AGENT,
        "Accept": "application/json",
    })
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
            payload = json.loads(resp.read().decode("utf-8", "replace"))
    except urllib.error.HTTPError as exc:
        raise FreeAPIError(f"{provider}: HTTP {exc.code} (not retried)") from exc
    except (urllib.error.URLError, TimeoutError, ValueError) as exc:
        raise FreeAPIError(f"{provider}: {exc}") from exc
    blob = {
        "provider": provider,
        "attribution": attribution,
        "fetched_at": datetime.now(timezone.utc).isoformat(),
        "fetched_at_epoch": time.time(),
        "from_cache": False,
        "data": payload,
    }
    _write_cache(key, blob)
    return blob


# ---------------------------------------------------------------- currency
def usd_rates() -> dict:
    """Daily USD reference rates incl. EGP. Attribution link is required
    by ExchangeRate-API terms; redistribution is prohibited, caching and
    commercial conversion are allowed. Signal only, never Ali's rate."""
    return _fetch_json(
        "https://open.er-api.com/v6/latest/USD",
        provider="ExchangeRate-API (open endpoint)",
        attribution="Rates By Exchange Rate API - https://www.exchangerate-api.com",
        ttl=12 * 3600,
    )


def frankfurter_rate(base: str = "EUR", symbols: str = "USD") -> dict:
    """ECB-blended fiat rates. NOTE: EGP is not supported and is silently
    omitted by the API, so this raises if a requested symbol is missing."""
    base, symbols = base.upper(), symbols.upper()
    url = ("https://api.frankfurter.dev/v1/latest?"
           + urllib.parse.urlencode({"base": base, "symbols": symbols}))
    blob = _fetch_json(url, provider="Frankfurter",
                       attribution="Frankfurter (ECB reference rates)",
                       ttl=12 * 3600)
    rates = (blob["data"] or {}).get("rates") or {}
    missing = [s for s in symbols.split(",") if s not in rates]
    if missing:
        raise FreeAPIError(f"Frankfurter: unsupported/missing symbols {missing}")
    return blob


# ------------------------------------------------------------------ crypto
def crypto_signal(coin_id: str = "btc-bitcoin") -> dict:
    """CoinPaprika public ticker, cached 15 min. Market signal only."""
    if not re.fullmatch(r"[a-z0-9-]+", coin_id):
        raise FreeAPIError("invalid coin id")
    return _fetch_json(
        f"https://api.coinpaprika.com/v1/tickers/{coin_id}?quotes=USD",
        provider="CoinPaprika",
        attribution="CoinPaprika - https://coinpaprika.com",
        ttl=15 * 60,
    )


def kraken_btc_usd() -> dict:
    """Kraken public BTC/USD ticker, cached 15 min. Market signal only."""
    return _fetch_json(
        "https://api.kraken.com/0/public/Ticker?pair=XBTUSD",
        provider="Kraken public API",
        attribution="Kraken public market data",
        ttl=15 * 60,
    )


# ------------------------------------------------------------------- games
def cheapshark_deals(page_size: int = 10) -> dict:
    """PC deal market signals, cached 6 h. Terms: descriptive UA (set),
    respect 429/Retry-After, no bulk catalogue building; user-facing links
    must use CheapShark redirect URLs (added here as redirect_url)."""
    page_size = max(1, min(page_size, 20))
    url = ("https://www.cheapshark.com/api/1.0/deals?"
           + urllib.parse.urlencode({"storeID": 1, "pageSize": page_size,
                                     "sortBy": "Deal Rating"}))
    blob = _fetch_json(url, provider="CheapShark",
                       attribution="CheapShark - https://www.cheapshark.com",
                       ttl=6 * 3600)
    for deal in blob["data"] if isinstance(blob["data"], list) else []:
        deal_id = deal.get("dealID")
        if deal_id:
            deal["redirect_url"] = (
                "https://www.cheapshark.com/redirect?dealID="
                + urllib.parse.quote(str(deal_id)))
    return blob


def gamerpower_giveaways(platform: str = "pc") -> dict:
    """Free-to-keep giveaway leads, cached 6 h. Attribution hyperlink to
    GamerPower is required. Every item still needs official-source,
    Egypt-availability, deadline and halal verification before posting."""
    if platform not in {"pc", "steam", "epic-games-store", "gog", "itchio"}:
        raise FreeAPIError("unsupported platform")
    return _fetch_json(
        "https://www.gamerpower.com/api/giveaways?"
        + urllib.parse.urlencode({"platform": platform, "type": "game"}),
        provider="GamerPower",
        attribution="GamerPower - https://www.gamerpower.com",
        ttl=6 * 3600,
    )


def freetogame_list(platform: str = "pc") -> dict:
    """Permanent free-to-play list (NOT free-to-keep), cached 24 h.
    Attribution hyperlink to FreeToGame.com is required."""
    if platform not in {"pc", "browser"}:
        raise FreeAPIError("unsupported platform")
    return _fetch_json(
        "https://www.freetogame.com/api/games?"
        + urllib.parse.urlencode({"platform": platform}),
        provider="FreeToGame",
        attribution="FreeToGame - https://www.freetogame.com",
        ttl=24 * 3600,
    )


# ---------------------------------------------------------------------- QR
def qr_png(public_text: str, size: int = 512) -> Path:
    """QR PNG for a PUBLIC url/text via QRServer (free commercial/print
    use). Cached on disk. Rejects URLs carrying credentials."""
    text = public_text.strip()
    if not text or len(text) > 900:
        raise FreeAPIError("QR text empty or too long")
    parsed = urllib.parse.urlparse(text)
    if parsed.scheme in {"http", "https"} and (parsed.username or parsed.password):
        raise FreeAPIError("refusing QR for a URL containing credentials")
    size = max(64, min(size, 1024))
    key = f"qr:{size}:{text}"
    digest = hashlib.sha256(key.encode()).hexdigest()[:32]
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    path = CACHE_DIR / f"qr-{digest}.png"
    if path.exists() and time.time() - path.stat().st_mtime <= 90 * 86400:
        return path
    url = ("https://api.qrserver.com/v1/create-qr-code/?"
           + urllib.parse.urlencode({"size": f"{size}x{size}", "data": text}))
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
            data = resp.read()
    except (urllib.error.URLError, TimeoutError) as exc:
        raise FreeAPIError(f"QRServer: {exc}") from exc
    if not data.startswith(b"\x89PNG"):
        raise FreeAPIError("QRServer: response is not a PNG")
    tmp = path.with_suffix(".tmp")
    tmp.write_bytes(data)
    tmp.replace(path)
    return path


# ------------------------------------------------------------- email / IP
_DOMAIN_RE = re.compile(r"^(?=.{1,253}$)([a-z0-9-]+\.)+[a-z]{2,}$")


def email_domain_check(email_or_domain: str) -> dict:
    """Disposable-domain signal. If an email is passed, only its domain
    leaves this machine (Kickbox open disposable check). Cached 7 days.
    This does not prove a mailbox exists. (Disify was tested too but
    needs a full address to return anything useful, so it is not used:
    customer emails stay local.)"""
    value = email_or_domain.strip().lower()
    domain = value.rsplit("@", 1)[-1]
    if not _DOMAIN_RE.match(domain):
        raise FreeAPIError("invalid domain")
    return _fetch_json(
        "https://open.kickbox.com/v1/disposable/" + urllib.parse.quote(domain),
        provider="Kickbox disposable check",
        attribution="Kickbox - https://kickbox.com",
        ttl=7 * 86400,
        cache_key=f"kickbox:{domain}",
    )


def ip_country(ip: str, *, consent_confirmed: bool = False) -> dict:
    """Country-only IP lookup. Requires explicit consent flag so customer
    IPs are never sent to a third party by accident. Cached 30 days."""
    if not consent_confirmed:
        raise FreeAPIError("IP lookup needs consent_confirmed=True")
    if not re.fullmatch(r"[0-9a-fA-F:.]+", ip.strip()):
        raise FreeAPIError("invalid IP")
    return _fetch_json(
        "https://api.country.is/" + urllib.parse.quote(ip.strip()),
        provider="country.is",
        attribution="country.is",
        ttl=30 * 86400,
        cache_key=f"countryis:{ip.strip()}",
    )


# ------------------------------------------------------------------ images
def openverse_images(query: str, page_size: int = 10) -> dict:
    """Openly-licensed image search filtered to commercial-use licenses.
    Per-item license/attribution fields are preserved and must be kept;
    Kings Shop image review (Gemini gate) still applies before any use.
    Anonymous limits are small, hence the 7-day cache."""
    page_size = max(1, min(page_size, 20))
    url = ("https://api.openverse.org/v1/images/?"
           + urllib.parse.urlencode({"q": query, "license_type": "commercial",
                                     "page_size": page_size}))
    return _fetch_json(url, provider="Openverse",
                       attribution="Made with Openverse - https://openverse.org",
                       ttl=7 * 86400)


_SAFE_ICON_SETS = {"mdi", "lucide", "tabler", "heroicons", "ri",
                   "carbon", "bi", "fluent"}


def iconify_search(query: str, prefix: str = "lucide") -> dict:
    """Icon search restricted to permissively-licensed sets
    (MIT/Apache/ISC). Other sets may need attribution or ban commercial
    use, so they are refused here. Cached 30 days."""
    if prefix not in _SAFE_ICON_SETS:
        raise FreeAPIError(f"icon set '{prefix}' not in the safe list "
                           f"{sorted(_SAFE_ICON_SETS)}")
    url = ("https://api.iconify.design/search?"
           + urllib.parse.urlencode({"query": query, "prefix": prefix,
                                     "limit": 32}))
    return _fetch_json(url, provider="Iconify",
                       attribution=f"Iconify set '{prefix}' (check set license)",
                       ttl=30 * 86400)


# --------------------------------------------------------- prayer / dates
def prayer_times_cairo(on: date | None = None) -> dict:
    """Aladhan Cairo timings, method 5 (Egyptian General Authority),
    matching the existing religion bot. Cached 30 days per date."""
    on = on or date.today()
    url = (f"https://api.aladhan.com/v1/timings/{on.strftime('%d-%m-%Y')}?"
           + urllib.parse.urlencode({"latitude": 30.0444, "longitude": 31.2357,
                                     "method": 5}))
    return _fetch_json(url, provider="Aladhan",
                       attribution="Aladhan - https://aladhan.com",
                       ttl=30 * 86400, cache_key=f"aladhan:cairo:{on.isoformat()}")


def egypt_holidays(year: int | None = None) -> dict:
    """Egypt public holidays via Nager.Date, cached 90 days."""
    year = year or date.today().year
    if not 2000 <= year <= 2100:
        raise FreeAPIError("invalid year")
    return _fetch_json(f"https://date.nager.at/api/v3/PublicHolidays/{year}/EG",
                       provider="Nager.Date",
                       attribution="Nager.Date - https://date.nager.at",
                       ttl=90 * 86400)


# -------------------------------------------------------------- text/news
def datamuse_words(means_like: str) -> dict:
    """English related-word ideas for copy/keywords, cached 30 days."""
    url = ("https://api.datamuse.com/words?"
           + urllib.parse.urlencode({"ml": means_like, "max": 20}))
    return _fetch_json(url, provider="Datamuse",
                       attribution="Datamuse - https://www.datamuse.com",
                       ttl=30 * 86400)


def dictionary_word(word: str) -> dict:
    if not re.fullmatch(r"[A-Za-z][A-Za-z'-]{0,40}", word.strip()):
        raise FreeAPIError("invalid word")
    return _fetch_json(
        "https://api.dictionaryapi.dev/api/v2/entries/en/"
        + urllib.parse.quote(word.strip().lower()),
        provider="Free Dictionary API",
        attribution="Free Dictionary API",
        ttl=30 * 86400,
    )


def translate_public_text(text: str, pair: str = "en|ar", *,
                          public_text: bool = False) -> dict:
    """MyMemory translation for PUBLIC text only: submissions may enter
    its translation memory. Anonymous quota is tiny (5k chars/day/IP)
    and was exhausted from this server on 2026-12-14, so expect 429.
    No contact email is ever sent."""
    if not public_text:
        raise FreeAPIError("translation needs public_text=True "
                           "(text may enter MyMemory's translation memory)")
    if len(text.encode()) > 450:
        raise FreeAPIError("text over 450 bytes; split it first")
    if not re.fullmatch(r"[a-z]{2}\|[a-z]{2}", pair):
        raise FreeAPIError("pair must look like en|ar")
    url = ("https://api.mymemory.translated.net/get?"
           + urllib.parse.urlencode({"q": text, "langpair": pair}))
    return _fetch_json(url, provider="MyMemory",
                       attribution="MyMemory - https://mymemory.translated.net",
                       ttl=30 * 86400)


def gdelt_news(query: str, max_records: int = 10) -> dict:
    """News lead search via GDELT DOC 2.0, cached 6 h. Free for commercial
    use with citation + link. Provider asks for <=1 request/5 s; the long
    cache keeps us far below that. Leads only, verify at the source."""
    max_records = max(1, min(max_records, 25))
    url = ("https://api.gdeltproject.org/api/v2/doc/doc?"
           + urllib.parse.urlencode({"query": query, "mode": "artlist",
                                     "format": "json",
                                     "maxrecords": max_records,
                                     "sort": "datedesc"}))
    return _fetch_json(url, provider="GDELT",
                       attribution="GDELT Project - https://www.gdeltproject.org",
                       ttl=6 * 3600)


# --------------------------------------------------------------------- CLI
def _main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("usd")
    sub.add_parser("eur-usd")
    sub.add_parser("btc")
    sub.add_parser("deals")
    sub.add_parser("giveaways")
    sub.add_parser("prayer")
    sub.add_parser("holidays")
    qr = sub.add_parser("qr"); qr.add_argument("text")
    dom = sub.add_parser("domain"); dom.add_argument("value")
    img = sub.add_parser("images"); img.add_argument("query")
    news = sub.add_parser("news"); news.add_argument("query")
    args = parser.parse_args()
    try:
        if args.cmd == "usd":
            blob = usd_rates()
            print(json.dumps({"USD_EGP": blob["data"]["rates"].get("EGP"),
                              "updated": blob["data"].get("time_last_update_utc"),
                              "attribution": blob["attribution"],
                              "from_cache": blob["from_cache"]}, indent=2))
        elif args.cmd == "eur-usd":
            print(json.dumps(frankfurter_rate("EUR", "USD")["data"], indent=2))
        elif args.cmd == "btc":
            print(json.dumps(crypto_signal()["data"], indent=2)[:800])
        elif args.cmd == "deals":
            for d in cheapshark_deals()["data"]:
                print(d.get("title"), d.get("salePrice"), d.get("redirect_url"))
        elif args.cmd == "giveaways":
            for g in gamerpower_giveaways()["data"][:10]:
                print(g.get("title"), "|", g.get("end_date"), "|", g.get("open_giveaway_url"))
        elif args.cmd == "prayer":
            print(json.dumps(prayer_times_cairo()["data"]["data"]["timings"], indent=2))
        elif args.cmd == "holidays":
            for h in egypt_holidays()["data"]:
                print(h["date"], h["localName"])
        elif args.cmd == "qr":
            print(qr_png(args.text))
        elif args.cmd == "domain":
            print(json.dumps(email_domain_check(args.value)["data"], indent=2))
        elif args.cmd == "images":
            for r in openverse_images(args.query)["data"].get("results", []):
                print(r.get("title"), "|", r.get("license"), "|", r.get("attribution"))
        elif args.cmd == "news":
            for a in gdelt_news(args.query)["data"].get("articles", []):
                print(a.get("seendate"), a.get("title"), a.get("url"))
    except FreeAPIError as exc:
        print(f"ERROR: {exc}")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(_main())
