#!/usr/bin/env python3
"""Publish confirmed-purchase product ids only.

Privacy contract: the public file contains ONLY {"product_ids": [...]}.
No customer, order, price, payment, timestamp or supplier detail is read
into the output. Source rows must be real delivered orders; cancelled,
pending, verification and unavailable products never qualify.
"""
import json
import pathlib
import re
import sqlite3

ROOT = pathlib.Path(__file__).resolve().parent.parent
HOME = pathlib.Path.home()
DB = HOME / "workspace/custom-connectors/custom.telegram/state/kings_shop.db"
INDEX = ROOT / "public/data/index.json"
OUT = ROOT / "public/data/recent-purchases.json"
ID_RE = re.compile(r"^[a-z0-9][a-z0-9-]{1,100}$")


def main() -> None:
    catalogue = json.loads(INDEX.read_text(encoding="utf-8"))
    available = {
        p["id"]
        for p in catalogue.get("products", [])
        if p.get("available") and isinstance(p.get("id"), str)
    }
    con = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
    try:
        rows = [json.loads(row[0]) for row in con.execute("SELECT data FROM orders")]
    finally:
        con.close()

    delivered = [
        row
        for row in rows
        if row.get("status") == "delivered" and not row.get("is_verification")
    ]
    delivered.sort(
        key=lambda row: str(row.get("delivered_at") or row.get("delivered_ts") or row.get("created_ts") or ""),
        reverse=True,
    )
    product_ids: list[str] = []
    for row in delivered:
        product_id = row.get("product_id")
        if (
            isinstance(product_id, str)
            and ID_RE.fullmatch(product_id)
            and product_id in available
            and product_id not in product_ids
        ):
            product_ids.append(product_id)
        if len(product_ids) >= 8:
            break

    OUT.write_text(
        json.dumps({"product_ids": product_ids}, ensure_ascii=False, separators=(",", ":")) + "\n",
        encoding="utf-8",
    )
    print(f"OK confirmed purchases {len(product_ids)} product ids only")


if __name__ == "__main__":
    main()
