"""Download the Olist public datasets.

Source: Olist (Brazilian marketplace) released two anonymised datasets under
CC BY-NC-SA 4.0:
  - "Marketing Funnel by Olist"  (qualified leads and closed deals, Jun 2017 - Jun 2018)
  - "Brazilian E-Commerce Public Dataset by Olist" (orders Sep 2016 - Oct 2018)
Mirror used here (plain CSV, MIT-licensed repo wrapper, data unmodified):
  https://github.com/mara/mara-olist-ecommerce-data

Writes data/raw/*.csv (gitignored; re-run to rebuild).
"""
import sys
from pathlib import Path
import requests

BASE = "https://raw.githubusercontent.com/mara/mara-olist-ecommerce-data/master/data"
FILES = {
    "olist-marketing-funnel/olist_marketing_qualified_leads_dataset.csv": "mql.csv",
    "olist-marketing-funnel/olist_closed_deals_dataset.csv": "closed_deals.csv",
    "olist-ecommerce/olist_orders_dataset.csv": "orders.csv",
    "olist-ecommerce/olist_order_items_dataset.csv": "order_items.csv",
    "olist-ecommerce/olist_order_payments_dataset.csv": "order_payments.csv",
    "olist-ecommerce/olist_sellers_dataset.csv": "sellers.csv",
    "olist-ecommerce/olist_customers_dataset.csv": "customers.csv",
    "olist-ecommerce/olist_products_dataset.csv": "products.csv",
    "olist-ecommerce/product_category_name_translation.csv": "category_translation.csv",
}

OUT = Path(__file__).resolve().parent.parent / "data" / "raw"


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    for remote, local in FILES.items():
        dest = OUT / local
        r = requests.get(f"{BASE}/{remote}", timeout=300)
        r.raise_for_status()
        dest.write_bytes(r.content)
        print(f"{local:28s} {len(r.content):>12,} bytes")
    return 0


if __name__ == "__main__":
    sys.exit(main())
