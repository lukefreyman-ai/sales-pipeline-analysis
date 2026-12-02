"""Build the pipeline analysis: load the Olist CSVs into DuckDB, run every SQL
file in sql/ in order, export each rpt_* table to results/ and write metrics.json.

    python run.py
"""
import json
import sys
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parent
SQL_DIR = ROOT / "sql"
RESULTS = ROOT / "results"
DB = ROOT / "data" / "pipeline.duckdb"


def main() -> int:
    raw = ROOT / "data" / "raw"
    if not (raw / "mql.csv").exists():
        print("data/raw is empty. Run: python src/download.py", file=sys.stderr)
        return 1

    RESULTS.mkdir(exist_ok=True)
    DB.unlink(missing_ok=True)
    con = duckdb.connect(str(DB))
    con.execute(f"SET file_search_path='{ROOT}'")

    for f in sorted(SQL_DIR.glob("*.sql")):
        print(f"running {f.name}")
        con.execute(f.read_text())

    tables = [r[0] for r in con.execute(
        "SELECT table_name FROM information_schema.tables "
        "WHERE table_name LIKE 'rpt_%' ORDER BY table_name").fetchall()]
    for t in tables:
        out = RESULTS / f"{t[4:]}.csv"
        con.execute(f"COPY {t} TO '{out}' (HEADER, DELIMITER ',')")
        print(f"  wrote {out.relative_to(ROOT)}")

    one = lambda q: con.execute(q).fetchone()
    funnel = {r[1]: (r[2], r[3], r[4]) for r in con.execute(
        "SELECT * FROM rpt_funnel ORDER BY stage_no").fetchall()}
    metrics = {
        "mqls": funnel["Marketing qualified lead"][0],
        "won": funnel["Deal won"][0],
        "mql_to_won_pct": funnel["Deal won"][2],
        "activated": funnel["Seller activated (1+ order)"][0],
        "won_to_activated_pct": funnel["Seller activated (1+ order)"][2],
        "scaled": funnel["Seller scaled (10+ orders)"][0],
        "activated_to_scaled_pct": funnel["Seller scaled (10+ orders)"][2],
        "mql_window": [str(x) for x in one(
            "SELECT MIN(first_contact_date), MAX(first_contact_date) FROM stg_mql")],
        "won_window": [str(x) for x in one(
            "SELECT MIN(won_date), MAX(won_date) FROM stg_deals")],
        "order_window": [str(x) for x in one(
            "SELECT MIN(purchased_at), MAX(purchased_at) FROM stg_order_lines")],
        "order_lines": one("SELECT COUNT(*) FROM stg_order_lines")[0],
        "gmv_from_won_deals_brl": round(one(
            "SELECT SUM(COALESCE(gmv,0)) FROM seller_revenue")[0], 2),
        "median_cycle_days": one(
            "SELECT MEDIAN(cycle_days) FROM pipeline WHERE is_won")[0],
        "median_days_to_first_order": one(
            "SELECT MEDIAN(days_to_first_order) FROM seller_revenue WHERE orders > 0")[0],
        "best_channel_by_win_rate": one(
            "SELECT channel || ' ' || win_rate_pct || '%' FROM rpt_channel "
            "WHERE mqls >= 200 AND channel <> 'unknown' ORDER BY win_rate_pct DESC LIMIT 1")[0],
        "worst_channel_by_win_rate": one(
            "SELECT channel || ' ' || win_rate_pct || '%' FROM rpt_channel "
            "WHERE mqls >= 200 AND channel <> 'unknown' ORDER BY win_rate_pct ASC LIMIT 1")[0],
        "top5pct_share_of_gmv": one(
            "SELECT pct_of_gmv FROM rpt_concentration WHERE bucket = 'top 5%'")[0],
        "reps_compared": one("SELECT COUNT(*) FROM rpt_rep")[0],
        "untagged_mqls": one("SELECT mqls FROM rpt_channel WHERE channel = 'unknown'")[0],
        "won_deals_with_zero_gmv": one(
            "SELECT COUNT(*) FROM seller_revenue WHERE COALESCE(gmv, 0) = 0")[0],
        "activation_pct_60day_window": one(
            "SELECT activation_in_window_pct FROM rpt_activation_window WHERE window_days = 60")[0],
        "won_after_order_data_ends": one(
            "SELECT won_after_data_ends FROM rpt_censored_deals")[0],
    }
    (RESULTS / "metrics.json").write_text(json.dumps(metrics, indent=2) + "\n")
    print("\nmetrics.json:")
    print(json.dumps(metrics, indent=2))
    con.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
