#!/usr/bin/env python3
"""Publish sanitized new-product / selling-price-change notifications.

Ali's rule (2026-12-24): price notifications are ONLY for a newly
available product or a product whose selling price actually changed.
A purchase is a separate confirmed-purchase notification.

Privacy contract: the public file contains only product ids, the event
kind, old/new SELLING prices in EGP and the change time. It never reads
or publishes supplier, cost, stock, customer or order details. The
one-time seed from the existing price-change queue reads only
product_id/kind/old_sell_egp/sell_egp/queued_at and validates every
event against the current public catalogue before publishing it.
"""
import fcntl
import json
import os
import pathlib
import re
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

ROOT = pathlib.Path(__file__).resolve().parent.parent
HOME = pathlib.Path.home()
INDEX = pathlib.Path(os.environ.get("KS_PRICE_NOTIF_INDEX", ROOT / "public/data/index.json"))
OUT = pathlib.Path(os.environ.get("KS_PRICE_NOTIF_OUT", ROOT / "public/data/price-notifications.json"))
STATE = pathlib.Path(os.environ.get(
    "KS_PRICE_NOTIF_STATE",
    HOME / "workspace/goals/1000-king-s-shop/hidden_files/website-price-notifications-state.json",
))
QUEUE = pathlib.Path(os.environ.get(
    "KS_PRICE_NOTIF_QUEUE",
    HOME / "workspace/goals/1000-king-s-shop/hidden_files/price-change-queue.jsonl",
))
ID_RE = re.compile(r"^[A-Za-z0-9_-]{1,120}$")
KINDS = {"new_available", "price_down", "price_up"}
TTL = timedelta(days=7)
MAX_EVENTS = 30
CAIRO = ZoneInfo("Africa/Cairo")


def parse_dt(value):
    if not isinstance(value, str) or not value:
        return None
    try:
        dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=CAIRO)
    return dt.astimezone(CAIRO)


def valid_price(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool) and 0 < value <= 10_000_000


def clean_event(raw, products, now):
    if not isinstance(raw, dict):
        return None
    pid = raw.get("product_id")
    kind = raw.get("kind")
    new_price = raw.get("new_price_egp")
    old_price = raw.get("old_price_egp")
    changed = parse_dt(raw.get("changed_at"))
    product = products.get(pid) if isinstance(pid, str) else None
    if not product or not ID_RE.fullmatch(pid) or kind not in KINDS:
        return None
    if not product.get("available") or not valid_price(new_price):
        return None
    # Stale events must disappear: the public catalogue price is truth.
    if product.get("selling_price_egp") != new_price:
        return None
    if kind == "new_available":
        old_price = None
    elif not valid_price(old_price) or old_price == new_price:
        return None
    elif kind == "price_down" and new_price > old_price:
        return None
    elif kind == "price_up" and new_price < old_price:
        return None
    if changed is None or changed < now - TTL or changed > now + timedelta(days=1):
        return None
    return {
        "product_id": pid,
        "kind": kind,
        "old_price_egp": old_price,
        "new_price_egp": new_price,
        "changed_at": changed.isoformat(timespec="seconds"),
    }


def seed_from_queue(products, now):
    """One-time seed with already-recorded genuine selling-price moves."""
    events = []
    try:
        lines = QUEUE.read_text(encoding="utf-8", errors="ignore").splitlines()
    except OSError:
        return events
    for line in lines:
        try:
            row = json.loads(line)
        except (TypeError, ValueError):
            continue
        if not isinstance(row, dict) or row.get("kind") not in {"price_down", "price_up"}:
            continue
        event = clean_event({
            "product_id": row.get("product_id"),
            "kind": row.get("kind"),
            "old_price_egp": row.get("old_sell_egp"),
            "new_price_egp": row.get("sell_egp"),
            "changed_at": row.get("queued_at"),
        }, products, now)
        if event:
            events.append(event)
    return events


def atomic_write(path, payload):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + f".tmp-{os.getpid()}")
    tmp.write_text(json.dumps(payload, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
    tmp.replace(path)


def main():
    now = datetime.now(CAIRO)
    catalogue = json.loads(INDEX.read_text(encoding="utf-8"))
    products = {
        p["id"]: p
        for p in catalogue.get("products", [])
        if isinstance(p, dict) and isinstance(p.get("id"), str) and ID_RE.fullmatch(p["id"])
    }
    current_prices = {
        pid: p["selling_price_egp"]
        for pid, p in products.items()
        if valid_price(p.get("selling_price_egp"))
    }
    current_available = {
        pid for pid, p in products.items()
        if p.get("available") and valid_price(p.get("selling_price_egp"))
    }

    STATE.parent.mkdir(parents=True, exist_ok=True)
    lock_path = STATE.with_name(STATE.name + ".lock")
    with lock_path.open("w", encoding="utf-8") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        try:
            state = json.loads(STATE.read_text(encoding="utf-8"))
            if not isinstance(state, dict) or not isinstance(state.get("prices"), dict):
                raise ValueError("invalid state")
            seeded = False
        except (OSError, ValueError):
            state = {"prices": {}, "available_ids": [], "events": []}
            seeded = True

        events = []
        for raw in state.get("events", []) if isinstance(state.get("events"), list) else []:
            event = clean_event(raw, products, now)
            if event:
                events.append(event)

        if seeded:
            events.extend(seed_from_queue(products, now))
        else:
            previous_prices = state.get("prices", {})
            previous_available = set(state.get("available_ids", []))
            stamp = now.isoformat(timespec="seconds")
            for pid in sorted(current_available):
                new_price = current_prices[pid]
                if pid not in previous_available:
                    events.append({
                        "product_id": pid,
                        "kind": "new_available",
                        "old_price_egp": None,
                        "new_price_egp": new_price,
                        "changed_at": stamp,
                    })
                    continue
                old_price = previous_prices.get(pid)
                if valid_price(old_price) and old_price != new_price:
                    events.append({
                        "product_id": pid,
                        "kind": "price_down" if new_price < old_price else "price_up",
                        "old_price_egp": old_price,
                        "new_price_egp": new_price,
                        "changed_at": stamp,
                    })

        # Latest event per product+kind only; a newer price move replaces
        # the older notice for that product instead of stacking duplicates.
        latest = {}
        for event in events:
            event = clean_event(event, products, now)
            if not event:
                continue
            key = (event["product_id"], event["kind"])
            if key not in latest or event["changed_at"] > latest[key]["changed_at"]:
                latest[key] = event
        # If a product both became available and later changed price, the
        # price event is the useful current notice.
        price_products = {pid for pid, kind in latest if kind.startswith("price_")}
        events = [
            event for (pid, kind), event in latest.items()
            if not (kind == "new_available" and pid in price_products)
        ]
        events.sort(key=lambda e: e["changed_at"], reverse=True)
        events = events[:MAX_EVENTS]

        atomic_write(STATE, {
            "prices": current_prices,
            "available_ids": sorted(current_available),
            "events": events,
            "updated_at": now.isoformat(timespec="seconds"),
        })
        atomic_write(OUT, {"events": events})
    print(f"OK price notifications {len(events)} new/price-change events only")


if __name__ == "__main__":
    main()
