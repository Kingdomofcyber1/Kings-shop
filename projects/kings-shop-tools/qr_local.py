#!/usr/bin/env python3
"""Generate QR codes locally (no external QR API, nothing leaves the machine).

Uses python-qrcode (BSD, github.com/lincolnloop/python-qrcode), pinned in ../venv.
Refuses URLs carrying credentials or token-like query parameters.

Usage:
  venv/bin/python bin/qr_local.py "https://t.me/kings_shop_helper_bot" out.png
  venv/bin/python bin/qr_local.py --bot          # default bot link -> qr-bot.png
"""
import argparse
import os
import sys
from urllib.parse import parse_qsl, urlparse

import qrcode

BOT_LINK = "https://t.me/kings_shop_helper_bot"
BAD_PARAMS = {"token", "key", "api_key", "password", "secret", "auth", "code"}


def validate(url):
    u = urlparse(url)
    if u.scheme not in ("http", "https"):
        raise ValueError("only http/https URLs")
    if u.username or u.password:
        raise ValueError("URL contains credentials")
    bad = {k.lower() for k, _ in parse_qsl(u.query)} & BAD_PARAMS
    if bad:
        raise ValueError(f"URL has sensitive query params: {sorted(bad)}")
    return url


def make(url, out_path):
    validate(url)
    img = qrcode.make(url)
    img.save(out_path)
    return out_path


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("url", nargs="?", default=BOT_LINK)
    ap.add_argument("--out", default="qr-bot.png")
    ap.add_argument("--bot", action="store_true", help="use the public bot link")
    args = ap.parse_args(argv)
    url = BOT_LINK if args.bot else args.url
    try:
        path = make(url, args.out)
    except ValueError as exc:
        print(f"refused: {exc}", file=sys.stderr)
        return 2
    print(f"{path} ({os.path.getsize(path)} bytes) <- {url}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
