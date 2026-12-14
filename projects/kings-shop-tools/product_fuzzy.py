#!/usr/bin/env python3
"""Fuzzy product search + near-duplicate detector for the Kings Shop catalogue.

Uses RapidFuzz (MIT, github.com/rapidfuzz/RapidFuzz), pinned in ../venv.
Local only: reads catalogue.json, prints name/price/availability.
Never prints supplier, cost, or notes fields.

Usage:
  venv/bin/python bin/product_fuzzy.py search "claud api" [--limit 10] [--all]
  venv/bin/python bin/product_fuzzy.py dupes [--threshold 92] [--limit 30]
"""
import argparse
import json
import os
import sys

from rapidfuzz import fuzz, process

CATALOGUE = os.path.expanduser(
    "catalogue.json"
)


def load_products(path=CATALOGUE):
    with open(path, encoding="utf-8") as fh:
        data = json.load(fh)
    return data["products"] if isinstance(data, dict) else data


def haystack(p):
    parts = [p.get("name_en") or "", p.get("name_ar") or "", p.get("id") or ""]
    kw = p.get("keywords") or []
    if isinstance(kw, list):
        parts += [str(k) for k in kw]
    return " | ".join(parts)


def search(query, products, limit=10, available_only=True):
    pool = [p for p in products if p.get("available")] if available_only else products
    scored = []
    for p in pool:
        fields = [p.get("name_en") or "", p.get("name_ar") or "",
                  (p.get("id") or "").replace("-", " ")]
        kw = p.get("keywords") or []
        if isinstance(kw, list):
            fields += [str(k) for k in kw]
        score = max(fuzz.WRatio(query, f) for f in fields if f)
        if score >= 55:
            scored.append((p, score))
    scored.sort(key=lambda t: -t[1])
    return scored[:limit]


def dupes(products, threshold=92, limit=30):
    pool = [p for p in products if p.get("available")]
    names = [(p.get("name_en") or p["id"]).lower() for p in pool]
    out = []
    for i, name in enumerate(names):
        for _text, score, j in process.extract(
            name, names[i + 1 :], scorer=fuzz.ratio, score_cutoff=threshold
        ):
            out.append((pool[i], pool[i + 1 + j], score))
    out.sort(key=lambda t: -t[2])
    return out[:limit]


def fmt(p, score=None):
    state = "available" if p.get("available") else "paused"
    head = f"{score:5.1f} " if score is not None else ""
    return (
        f"{head}{p['id']} | {p.get('name_en')} | {p.get('name_ar')} | "
        f"{p.get('selling_price_egp')} EGP | {state}"
    )


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("search")
    s.add_argument("query")
    s.add_argument("--limit", type=int, default=10)
    s.add_argument("--all", action="store_true", help="include paused products")
    d = sub.add_parser("dupes")
    d.add_argument("--threshold", type=float, default=92)
    d.add_argument("--limit", type=int, default=30)
    args = ap.parse_args(argv)

    products = load_products()
    if args.cmd == "search":
        hits = search(args.query, products, args.limit, not args.all)
        if not hits:
            print("no matches")
            return 1
        for p, score in hits:
            print(fmt(p, score))
    else:
        pairs = dupes(products, args.threshold, args.limit)
        if not pairs:
            print("no near-duplicates above threshold")
            return 0
        for a, b, score in pairs:
            print(f"{score:5.1f} {a['id']} ({a.get('selling_price_egp')} EGP)"
                  f"  <>  {b['id']} ({b.get('selling_price_egp')} EGP)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
