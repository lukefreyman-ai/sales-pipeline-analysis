-- Sales cycle: first contact to won, and the revenue that follows each speed band.
CREATE OR REPLACE TABLE rpt_cycle_overall AS
SELECT
    COUNT(*)                                     AS won_deals,
    ROUND(AVG(cycle_days), 1)                    AS mean_days,
    ROUND(MEDIAN(cycle_days), 0)                 AS median_days,
    ROUND(QUANTILE_CONT(cycle_days, 0.25), 0)    AS p25_days,
    ROUND(QUANTILE_CONT(cycle_days, 0.75), 0)    AS p75_days,
    ROUND(QUANTILE_CONT(cycle_days, 0.90), 0)    AS p90_days,
    MAX(cycle_days)                              AS max_days
FROM pipeline WHERE is_won;

CREATE OR REPLACE TABLE rpt_cycle_band AS
SELECT
    CASE WHEN p.cycle_days <= 7 THEN '1. 0-7 days'
         WHEN p.cycle_days <= 30 THEN '2. 8-30 days'
         WHEN p.cycle_days <= 90 THEN '3. 31-90 days'
         ELSE '4. 91+ days' END                                    AS cycle_band,
    COUNT(*)                                                       AS won,
    ROUND(100.0 * COUNT(*) FILTER (WHERE r.orders > 0) / COUNT(*), 1) AS activation_pct,
    ROUND(SUM(COALESCE(r.gmv, 0)) / COUNT(*), 0)                   AS gmv_per_won_brl
FROM pipeline p
LEFT JOIN seller_revenue r USING (seller_id)
WHERE p.is_won
GROUP BY 1
ORDER BY 1;
