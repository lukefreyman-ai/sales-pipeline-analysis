-- Win rate and downstream revenue by the channel the lead came from.
CREATE OR REPLACE TABLE rpt_channel AS
SELECT
    p.origin                                                       AS channel,
    COUNT(*)                                                       AS mqls,
    COUNT(*) FILTER (WHERE p.is_won)                               AS won,
    ROUND(100.0 * COUNT(*) FILTER (WHERE p.is_won) / COUNT(*), 1)  AS win_rate_pct,
    COUNT(*) FILTER (WHERE r.orders > 0)                           AS activated,
    ROUND(SUM(COALESCE(r.gmv, 0)), 0)                              AS gmv_brl,
    ROUND(SUM(COALESCE(r.gmv, 0)) / COUNT(*), 0)                   AS gmv_per_mql_brl,
    ROUND(MEDIAN(p.cycle_days), 0)                                 AS median_cycle_days
FROM pipeline p
LEFT JOIN seller_revenue r USING (seller_id)
GROUP BY 1
ORDER BY mqls DESC;
