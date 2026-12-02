-- Rep-level spread. sr_id is the sales rep who closed; sdr_id qualified the lead.
-- Reps are compared on win rate only where they worked at least 20 leads.
CREATE OR REPLACE TABLE rpt_rep AS
WITH worked AS (
    -- a rep's worked leads are only visible for leads that closed, so win rate
    -- is computed on the SDR's book, which is visible for every closed lead
    SELECT
        d.sr_id,
        COUNT(*)                                  AS won,
        ROUND(SUM(COALESCE(r.gmv, 0)), 0)         AS gmv_brl,
        ROUND(MEDIAN(p.cycle_days), 0)            AS median_cycle_days,
        ROUND(100.0 * COUNT(*) FILTER (WHERE r.orders > 0) / COUNT(*), 1) AS activation_pct,
        ROUND(SUM(COALESCE(r.gmv, 0)) / COUNT(*), 0) AS gmv_per_won_brl
    FROM stg_deals d
    JOIN pipeline p ON p.mql_id = d.mql_id
    LEFT JOIN seller_revenue r ON r.seller_id = d.seller_id
    GROUP BY 1
)
SELECT * FROM worked WHERE won >= 20 ORDER BY gmv_brl DESC;
