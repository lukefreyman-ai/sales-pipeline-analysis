-- Four-stage funnel. A lead is "activated" once the seller it became has booked
-- at least one order; "scaled" once that seller has booked 10 or more orders.
CREATE OR REPLACE TABLE rpt_funnel AS
WITH s AS (
    SELECT
        COUNT(*)                             AS mqls,
        COUNT(*) FILTER (WHERE p.is_won)     AS won,
        COUNT(*) FILTER (WHERE r.orders > 0) AS activated,
        COUNT(*) FILTER (WHERE r.orders >= 10) AS scaled
    FROM pipeline p
    LEFT JOIN seller_revenue r USING (seller_id)
), stages AS (
    SELECT 1 AS stage_no, 'Marketing qualified lead' AS stage, mqls AS leads, NULL::BIGINT AS prior FROM s
    UNION ALL SELECT 2, 'Deal won',                    won,       mqls      FROM s
    UNION ALL SELECT 3, 'Seller activated (1+ order)', activated, won       FROM s
    UNION ALL SELECT 4, 'Seller scaled (10+ orders)',  scaled,    activated FROM s
)
SELECT
    stage_no,
    stage,
    leads,
    ROUND(100.0 * leads / (SELECT mqls FROM s), 1) AS pct_of_mqls,
    CASE WHEN prior IS NULL THEN NULL ELSE ROUND(100.0 * leads / prior, 1) END AS step_conversion_pct
FROM stages
ORDER BY stage_no;
