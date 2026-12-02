-- Where won deals actually turn into revenue: by business segment and lead type.
CREATE OR REPLACE TABLE rpt_segment AS
SELECT
    d.business_segment                                             AS segment,
    COUNT(*)                                                       AS won,
    COUNT(*) FILTER (WHERE r.orders > 0)                           AS activated,
    ROUND(100.0 * COUNT(*) FILTER (WHERE r.orders > 0) / COUNT(*), 1) AS activation_pct,
    ROUND(SUM(COALESCE(r.gmv, 0)), 0)                              AS gmv_brl,
    ROUND(SUM(COALESCE(r.gmv, 0)) / COUNT(*), 0)                   AS gmv_per_won_brl,
    ROUND(MEDIAN(r.days_to_first_order), 0)                        AS median_days_to_first_order
FROM stg_deals d
LEFT JOIN seller_revenue r USING (seller_id)
GROUP BY 1
HAVING COUNT(*) >= 10
ORDER BY gmv_brl DESC;

CREATE OR REPLACE TABLE rpt_lead_type AS
SELECT
    p.lead_type,
    COUNT(*) FILTER (WHERE p.is_won)                               AS won,
    COUNT(*) FILTER (WHERE r.orders > 0)                           AS activated,
    ROUND(SUM(COALESCE(r.gmv, 0)), 0)                              AS gmv_brl,
    ROUND(SUM(COALESCE(r.gmv, 0)) / NULLIF(COUNT(*) FILTER (WHERE p.is_won), 0), 0) AS gmv_per_won_brl
FROM pipeline p
LEFT JOIN seller_revenue r USING (seller_id)
WHERE p.is_won
GROUP BY 1
HAVING COUNT(*) >= 10
ORDER BY gmv_brl DESC;
