# Kings Shop Website (prototype)

Static GitHub Pages prototype beside the current Muse site. Data comes only from the sanitized `public-products.json` payload via `scripts/sync_products.py`; never commit the raw catalogue, supplier/cost/customer data, or secrets.

## Sync
```sh
python3 scripts/sync_products.py
```
Then commit `data/products.json`. Orders go to https://t.me/kings_shop_helper_bot

## Security
No external scripts/fonts/trackers; CSP meta; product text rendered with `textContent` only; order links allowlisted to t.me.
