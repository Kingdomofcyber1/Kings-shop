#!/usr/bin/env python3
"""Lint an ad caption against Ali's standing Kings Shop rules (stdlib only).

Catches before posting: King's Shop apostrophe, instant-delivery claims,
fake scarcity / stock counts, banned halal categories (Netflix/music),
supplier/cost leaks, missing bot link, missing price, EGP/USD mismatch
at the fixed 57 EGP/USD working rate.

Usage:
  python3 bin/caption_lint.py caption.txt
  echo "..." | python3 bin/caption_lint.py -
Exit 0 = clean (warnings allowed), 1 = errors found.
"""
import re
import sys

RATE = 57
BOT_LINK = "https://t.me/kings_shop_helper_bot"

ERRORS = [
    (r"King['’]s Shop|King Shop\b", "brand must be exactly 'Kings Shop'"),
    (r"تسليم فوري|instant delivery|delivered instantly|فوريًا|فوريا",
     "never claim instant delivery; manual after payment confirmation"),
    (r"قرب يخلص|almost gone|hurry|last chance|آخر فرصة|الحق قبل",
     "fake-scarcity framing is banned"),
    (r"(stock|المخزون|الكمية|متبقي|باقي)\D{0,12}\d+",
     "never publish a stock count"),
    (r"netflix|نتفليكس|spotify(?! premium)|apple music|youtube premium",
     "banned category check (movie/music; Spotify Premium is the exception)"),
    (r"supplier|المورد|تكلفتنا|سعر الشراء|cost price|margin|هامش الربح",
     "supplier/cost leak in customer copy"),
    (r"guaranteed|مضمون 100|ضمان مدى الحياة|lifetime warranty",
     "warranty is supplier policy as-is; no absolute guarantees"),
]
WARNINGS = [
    (r"limited stock|كمية محدودة", "limited-stock framing: only if genuinely verified low"),
]


def lint(text):
    errors, warnings = [], []
    for pattern, msg in ERRORS:
        if re.search(pattern, text, re.I):
            errors.append(msg)
    for pattern, msg in WARNINGS:
        if re.search(pattern, text, re.I):
            warnings.append(msg)
    if BOT_LINK not in text:
        warnings.append(f"bot link missing ({BOT_LINK})")
    egp = re.search(r"([\d,]+)\s*(EGP|جنيه)", text)
    usd = re.search(r"\$\s*([\d.]+)", text)
    if not egp and not usd:
        warnings.append("no price found")
    if egp and usd:
        egp_v = float(egp.group(1).replace(",", ""))
        usd_v = float(usd.group(1))
        if usd_v and abs(egp_v / usd_v - RATE) / RATE > 0.03:
            errors.append(
                f"EGP/USD mismatch: {egp_v} EGP vs ${usd_v} "
                f"(implies {egp_v / usd_v:.1f}, working rate {RATE})"
            )
    return errors, warnings


def main(argv=None):
    argv = argv or sys.argv[1:]
    if not argv or argv[0] == "-":
        text = sys.stdin.read()
    else:
        with open(argv[0], encoding="utf-8") as fh:
            text = fh.read()
    errors, warnings = lint(text)
    for e in errors:
        print(f"ERROR: {e}")
    for w in warnings:
        print(f"warn:  {w}")
    if not errors and not warnings:
        print("clean")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
