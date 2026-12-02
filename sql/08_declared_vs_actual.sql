-- Does what a lead claims about itself predict the revenue it brings?
CREATE OR REPLACE TABLE rpt_declared AS
WITH d AS (
    SELECT
        CASE WHEN declared_monthly_revenue IS NULL THEN '0. not given'
             WHEN declared_monthly_revenue = 0      THEN '1. zero declared'
             WHEN declared_monthly_revenue < 10000  THEN '2. under 10k'
             WHEN declared_monthly_revenue < 100000 THEN '3. 10k-100k'
             ELSE '4. 100k+' END                         AS declared_band,
        s.orders, s.gmv
    FROM stg_deals t
    LEFT JOIN seller_revenue s USING (seller_id)
)
SELECT
    declared_band,
    COUNT(*)                                             AS won,
    ROUND(100.0 * COUNT(*) FILTER (WHERE orders > 0) / COUNT(*), 1) AS activation_pct,
    ROUND(SUM(COALESCE(gmv, 0)), 0)                      AS gmv_brl,
    ROUND(SUM(COALESCE(gmv, 0)) / COUNT(*), 0)           AS gmv_per_won_brl
FROM d GROUP BY 1 ORDER BY 1;
